"""Does a provider list its records in the same order at every page size? (#934)

Usage, with the Python of scholar's environment (the checkout's modules
tangled, or an installed scholar):

    python doc/eval/provider-pages/order.py [--pages N] PROVIDER [QUERY]

PROVIDER is s2, openalex, wos, scopus, ieee or dblp. Scholar's search asks
for the first page itself, so the request, its key and its pace are
scholar's. The script then sends the same request again for the next places,
N pages of that size (default 2), and for all of them again in pages of half
the size: 3 N requests in all (6 by default, 3 with --pages 1).

It prints how many records the two readings share, how many only one of them
has (each is a paper that a search loses at the border of two pages), how many
come twice in the small pages, and how many are at another place. The ids and
places go to standard output as JSON with --json. A key is never printed: some
services have it in the URL, so a request that fails is told without its URL.

OpenAlex is asked without a key, since scholar pages with a cursor when it has
one. IEEE counts the requests against its 200 a day. The script ends at the
first answer that is not a list of records.
"""

import argparse
import json
import os
import re
import sys
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

os.environ.pop("OPENALEX_API_KEY", None)

import requests.adapters  # noqa: E402

from scholar import network, providers  # noqa: E402

# the size and the place in a request, how the place counts, the records, their
# id, and the size to ask for: scholar's, but for Scopus's 25, which has no half
WAYS = {
    "api.semanticscholar.org": (
        "limit", "offset", "from 0", ("data",), "paperId", 100),
    "api.openalex.org": (
        "per-page", "page", "pages", ("results",), "id", 200),
    "api.clarivate.com/apis": (
        "limit", "page", "pages", ("hits",), "uid", 50),
    "wos-api.clarivate.com": (
        "count", "firstRecord", "from 1",
        ("Data", "Records", "records", "REC"), "UID", 100),
    "api.elsevier.com": (
        "count", "start", "from 0", ("search-results", "entry"), "eid", 24),
    "ieeexploreapi.ieee.org": (
        "max_records", "start_record", "from 1", ("articles",),
        "article_number", 200),
    "sparql.dblp.org": (
        "LIMIT", "OFFSET", "from 0", ("results", "bindings"), "work", 100),
}
FIRST_SIZE = {"s2": 100, "openalex": 200, "wos": 100, "scopus": 24,
              "ieee": 200, "dblp": 100}


class FirstRequest(BaseException):
    """Scholar has made its first request, which nothing has sent yet."""


def scholars_request(provider, query, size):
    """The request that a search of scholar begins with; it is not sent."""
    kept = []

    def keep(adapter, request, **kwargs):
        kept.append(request)
        raise FirstRequest

    send = requests.adapters.HTTPAdapter.send
    requests.adapters.HTTPAdapter.send = keep
    try:
        provider.search(query, limit=size)
    except FirstRequest:
        pass
    finally:
        requests.adapters.HTTPAdapter.send = send
    if not kept:
        sys.exit(f"{provider.name} asked for nothing: "
                 f"{provider.last_error or 'is its key set?'}")
    return kept[0]


def way_of(request):
    """The row of `WAYS` for the service that `request` goes to."""
    return next(way for host, way in WAYS.items() if host in request.url)


def at(request, start, size):
    """`request` for the `size` places from `start` (0 is the first) on."""
    size_name, start_name, counting, *_ = way_of(request)
    place = {"from 0": start, "from 1": start + 1,
             "pages": start // size + 1}[counting]
    again = request.copy()
    if size_name == "LIMIT":
        [(field, sparql)] = parse_qsl(request.body)
        sparql, found = re.subn(r"LIMIT \d+ OFFSET \d+",
                                f"LIMIT {size} OFFSET {place}", sparql)
        if found != 1:
            sys.exit("the query has not one page")
        again.prepare_body({field: sparql}, None)
        return again
    url = urlsplit(request.url)
    asked = dict(parse_qsl(url.query, keep_blank_values=True))
    asked[size_name], asked[start_name] = size, place
    again.url = urlunsplit(url._replace(query=urlencode(asked)))
    return again


def sent(provider, request):
    """The answer to `request`, paced by scholar, and the seconds it took.

    An error of requests quotes the URL, which holds IEEE's key, so a failure
    ends the script with scholar's reason for it and with no traceback.
    A redirect is not followed: requests sends the header with the key along,
    to whatever host, and the request after it would not be counted.
    """
    try:
        provider._limiter.acquire()
        begun = time.monotonic()
        response = network.new_session().send(
            request, timeout=60, allow_redirects=False)
        seconds = time.monotonic() - begun
        provider._limiter.record_response(response)
        return response, seconds
    except Exception as error:
        reason = network.request_failure_reason(error)
    # not in the except block, where the error would be this one's context
    sys.exit(f"{provider.name}: {reason}; nothing more is asked")


def records(provider, request):
    """The ids that the service lists for `request`."""
    response, seconds = sent(provider, request)
    host = urlsplit(request.url).netloc
    print(f"{host}: HTTP {response.status_code}, "
          f"{len(response.content):,} bytes, "
          f"{seconds:.1f} s", file=sys.stderr)
    if response.status_code != 200:
        sys.exit("no list of records; nothing more is asked")
    try:
        return ids_in(response.json(), way_of(request))
    except (ValueError, LookupError, TypeError, AttributeError) as error:
        problem = type(error).__name__
    sys.exit(f"the answer is not a list of records ({problem}); "
             "nothing more is asked")


def ids_in(found, way):
    """The ids of the records in the answer `found`, in their order."""
    *_, path, name, _ = way
    for key in path:
        found = found[key]
    if name == "work":  # DBLP's rows come in no order; scholar sorts them
        found = sorted((row for row in found if name in row), key=lambda row: (
            -int(row.get("year", {"value": 0})["value"]),
            row[name]["value"]))
    ids = [entry.get(name) for entry in found]
    return [i["value"] if isinstance(i, dict) else i for i in ids if i]


def main() -> int:
    """Read the same places twice and compare."""
    parser = argparse.ArgumentParser(
        description=__doc__.partition("\n")[0])
    parser.add_argument("provider", choices=sorted(FIRST_SIZE))
    parser.add_argument("query", nargs="?", default="literate programming")
    parser.add_argument("--pages", type=int, default=2)
    parser.add_argument("--json", action="store_true")
    options = parser.parse_args()
    provider = providers.get_provider(options.provider)
    request = scholars_request(
        provider, options.query, FIRST_SIZE[options.provider])
    size = way_of(request)[-1]
    places = options.pages * size
    large, small = (
        [i for start in range(0, places, step)
         for i in records(provider, at(request, start, step))]
        for step in (size, size // 2))
    moved = sum(a != b for a, b in zip(large, small))
    print(f"{provider.name}, {options.query!r}: places 1 to {places}, pages "
          f"of {size} and of {size // 2}: {len(set(large) & set(small))} in "
          f"both, {len(set(large) - set(small))} only in the large pages, "
          f"{len(set(small) - set(large))} only in the small ones, "
          f"{len(small) - len(set(small))} twice in the small ones, "
          f"{len(large) - len(set(large))} twice in the large ones, "
          f"{moved} at another place", file=sys.stderr)
    if options.json:
        json.dump({"large": large, "small": small}, sys.stdout, indent=1)
    return int(set(large) != set(small) or moved > 0)


if __name__ == "__main__":
    sys.exit(main())
