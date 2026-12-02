"""The site's root: / goes to the default council, the council list at /cities, search across every council at
/search.html, and _redirects."""
import datetime as dt, html
import build
import search_page
from core import city as cities

e = html.escape
DEFAULT = "guelph"  # where the bare domain lands


def card(b):
    image = f'<img src="{b["slug"]}/theme/card.jpg" alt="" loading="lazy">' if b.get("themed") else ""
    latest = b.get("latest")
    when = ""
    if latest:
        day = dt.date.fromisoformat(latest["date"])
        when = f'Latest: {day:%B} {day.day}, {day.year}, <span class="mt">{e(latest["title"])}</span>.'
    count = b.get("count", 0)
    accent = (cities.load(b["slug"]).get("theme") or {}).get("accent")
    style = f' style="--accent:{accent}"' if accent else ""
    return (f'<a class="council"{style} href="{b["slug"]}/">{image}<div><h2>{e(b["name"])}</h2>'
            f'<p>{e(b["council"])}. {count} meeting{"s" if count != 1 else ""} summarized. {when}</p></div></a>')


def write(out, built):
    """built: what build.build_city returned for each council, keyed by slug."""
    shown = [built[s] for s in cities.all_slugs() if s in built and built[s].get("count")]
    years = sorted({y for b in shown if b.get("first") for y in range(int(b["first"][:4]), dt.date.today().year + 1)})
    many = len(shown) > 1
    (out / "cities.html").write_text(build.page("cityhallvotes.ca: council votes and meetings", f"""
<header class="top"><div class="eyebrow">Ontario council meetings, in brief</div><h1>City Hall Votes</h1>
<p class="lede">Summaries of council and committee meetings, how each member voted, and searchable transcripts{' for ' + str(len(shown)) + ' councils' if many else ''}.
Pick a council, or search {'all of them' if many else 'its records'} at once.</p>
{search_page.mini_form(placeholder="Search every council's votes, minutes and transcripts")}</header>
<div class="councils">{"".join(card(b) for b in shown)}</div>""", script=False))
    # Cloudflare answers / with the redirect rule below; this page covers anywhere that rule doesn't apply.
    home = DEFAULT if DEFAULT in built else (shown[0]["slug"] if shown else None)
    if home:
        (out / "index.html").write_text(build.page(
            "cityhallvotes.ca", f'<header class="top"><h1>City Hall Votes</h1><p class="lede"><a href="{home}/">Continue to '
            f'{e(built[home]["name"])}</a> or see <a href="cities.html">all councils</a>.</p></header>', script=False,
            head=f'<meta http-equiv="refresh" content="0;url={home}/">'))
    (out / "search.html").write_text(build.page("Search every council", search_page.page_body([str(y) for y in years]),
                                                 extra_js=search_page.script()))
    # Cloudflare serves this file as rules; old links to a town's name go to the council that covers it.
    rules = [f"/ /{home}/ 302"] if home else []
    for slug in cities.all_slugs():
        if slug in built:
            for alias in cities.load(slug).get("redirect_from", []):
                rules += [f"/{alias} /{slug}/ 301", f"/{alias}/ /{slug}/ 301", f"/{alias}/* /{slug}/:splat 301"]
    (out / "_redirects").write_text("".join(r + "\n" for r in rules))
