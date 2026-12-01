"""Public pages and bulk reuse of the distinct CC BY-SA Belgian collection."""
import json

from flask import Blueprint, Response, abort, jsonify, request, stream_with_context

from utils.listing_translation import translate_listings
from utils.forem import CREDIT, LICENSE, SOURCE, filters, open_collection, public_job

forem = Blueprint("forem", __name__)
PAGE_SIZE = 12


@forem.get("")
def jobs():
    page = request.args.get("page", 1, type=int)
    if page is None or not 1 <= page <= 2**31 - 1:
        abort(400)
    with open_collection() as conn:
        if conn is None:
            return jsonify(message="The Belgian collection is awaiting its first edition."), 503
        where, params = filters(request.args.get("region", ""))
        total = conn.execute("SELECT count(*) FROM ads WHERE " + where, params).fetchone()[0]
        pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
        page = min(pages, page)
        rows = conn.execute("SELECT * FROM ads WHERE " + where + " ORDER BY id DESC LIMIT ? OFFSET ?",
                            [*params, PAGE_SIZE, (page - 1) * PAGE_SIZE])
        items = [public_job(row, summary=True) for row in rows]
        edition = conn.execute("SELECT edition FROM publication").fetchone()[0]
    return jsonify(jobs=translate_listings(items, request.args.get("lang"), summary=True), total=total, page=page, pages=pages,
                   edition=edition, credit=CREDIT, license=LICENSE, source_url=SOURCE, download="/api/collections/leforem/download")


@forem.get("/<int:ref>")
def detail(ref):
    where, params = filters()
    with open_collection() as conn:
        row = conn.execute("SELECT * FROM ads WHERE id = ? AND " + where, [str(ref), *params]).fetchone() if conn else None
        if row is None:
            abort(404)
        item = public_job(row)
    translate_listings([item], request.args.get("lang"))
    return jsonify(item)


@forem.get("/download")
def download():
    where, params = filters()
    with open_collection() as conn:
        if conn is None:
            abort(503)

    @stream_with_context
    def entries():
        with open_collection() as conn:
            for row in conn.execute("SELECT * FROM ads WHERE " + where + " ORDER BY id", params):
                yield json.dumps(public_job(row), ensure_ascii=False) + "\n"
    return Response(entries(), mimetype="application/x-ndjson", headers={
        "Link": f'<{LICENSE}>; rel="license", <{SOURCE}>; rel="source"',
        "Content-Disposition": 'attachment; filename="le-forem-belgium.ndjson"'})
