#!/bin/python3

import argparse
import datetime
import os
import shutil
import subprocess
import sys

# Third party
import pytz
import yaml
from bs4 import BeautifulSoup as bs
from feedgen.feed import FeedGenerator

# Local
from daft import config


class Page:
    def __init__(self, file_path: str, render: str, metadata, raw_page_content: str):
        self.render = render
        self.raw_page_content = raw_page_content
        self.metadata = metadata
        self.file_path = file_path


class Category:
    def __init__(self, name: str, config: config.Config):
        self.name = name
        self.config = config


class FeedPage:
    def __init__(self, page: Page, category: Category):
        self.page = page
        self.category = category


parser = argparse.ArgumentParser(description="A static site generator")
parser.add_argument("project")
parser.add_argument(
    "-o",
    "--out",
)

REQUIRED_TAGS = ["title"]

RESERVED_TAGS = [
    "links",
    "content",
    "title",
    "nav",
    "rss",
    "atom",
    "site-name",
    "subdomain",
    "links",
]

MAX_RECURSIONS = 256

nav_rendered = ""
site_config: config.Config

output_dir = ""
input_dir = ""

feed_pages: list[FeedPage] = []


def get_categories(input_dir: str) -> list[Category]:
    categories = []
    pages_directory = input_dir + "pages/"
    pages_root = os.listdir(pages_directory)
    pages_root.sort()
    for p in pages_root:
        if os.path.isdir(pages_directory + p):
            if not os.path.exists(f"{pages_directory}{p}/config"):
                complain(f"Missing config for category {p}")

            with open(f"{pages_directory}{p}/config") as conf:
                category_opts = config.parse_config(conf.read(), "category")
                if category_opts == None:
                    complain(f"Couldnt parse config {p}")
                else:
                    categories.append(Category(p + "/", category_opts))

    return categories


def render_page(file_path: str, page_path: str) -> Page:

    with open(file_path) as f:
        raw_content = f.read()
        metadata_split = raw_content.split("---\n", 2)
        if len(metadata_split) < 3:
            complain("Missing metadata in " + file_path)

        data = yaml.safe_load(metadata_split[1])
        page_content = metadata_split[2]

        for t in REQUIRED_TAGS:
            if not t in data:
                complain("Metadata of " + file_path + " missing key: " + t)

    if not os.path.exists(file_path):
        complain(file_path + " does not exist")
    try:
        process = subprocess.run(
            ["lowdown", "--html-no-skiphtml", "--html-no-escapehtml"],
            check=True,
            capture_output=True,
            input=page_content,
            encoding="utf8",
        )
        page_content = process.stdout
    except subprocess.CalledProcessError, FileNotFoundError:
        complain("Lowdown faced an error. Is it installed?")

    # Render into layout
    if "layout" in data:
        layout = data["layout"]
    else:
        layout = site_config.get("default-layout")

    with open(input_dir + "layouts/" + layout) as t:
        rendered = t.read()

    if not "{{ content }}" in rendered:
        print("No {{ content }} found in " + layout)
    rendered = rendered.replace("{{ content }}", page_content)

    # Replace directives
    rendered = render_section(rendered, 0, data, "main")

    return Page(page_path, rendered, data, page_content)


# Required for recursive tag rendering of custom tags
def render_section(rendered: str, recursions: int, data, debug_tag: str):
    if recursions > MAX_RECURSIONS:
        complain(
            f"Too many recursions on section {debug_tag}! Current section content:\n{rendered}"
        )

    # Replace directives
    title = data["title"]
    rendered = rendered.replace("{{ title }}", title)

    rendered = rendered.replace("{{ nav }}", nav_rendered)
    rendered = rendered.replace(
        "{{ rss }}",
        f"<a href={site_config.get('url')}{site_config.get('subdomain')}/rss.xml>rss feed</a>",
    )
    rendered = rendered.replace("{{ site-name }}", site_config.get("site-name"))
    rendered = rendered.replace("<p></p>", "")

    # Add subdomain to local links
    rendered = rendered.replace('src="/', f'src="{site_config.get("subdomain")}/')
    rendered = rendered.replace('href="/', f'href="{site_config.get("subdomain")}/')
    rendered = rendered.replace("src='/", f"src='{site_config.get('subdomain')}/")
    rendered = rendered.replace("href='/", f"href='{site_config.get('subdomain')}/")

    while rendered.find("{{") != -1:
        start_braces = rendered.find("{{")
        end_braces = rendered.find("}}")
        section = rendered[start_braces : end_braces + 2]
        tag = section[3:-3].strip()
        file_path = input_dir + "layouts/" + tag
        if tag in RESERVED_TAGS:
            rendered = rendered.replace("{{ " + tag + " }}", "{-{ " + tag + " }-}")
            continue
        if not os.path.exists(file_path):
            complain("Tag does not exist in layouts/ or built in " + section)

        with open(file_path) as t:
            layout = render_section(t.read(), recursions + 1, data, section)

        rendered = rendered.replace("<p>" + section + "\n</p>", layout)
        rendered = rendered.replace("<p>" + section + "</p>", layout)
        rendered = rendered.replace(section, layout)

    for t in RESERVED_TAGS:
        rendered = rendered.replace(f"{{-{{ {t} }}-}}", f"{{{{ {t} }}}}")

    rendered = rendered.replace(
        "{{ atom }}", f"{site_config.get('url')}{site_config.get('subdomain')}/atom.xml"
    )

    return rendered


def main():
    args = parser.parse_args()
    global output_dir
    global input_dir
    output_dir = "out/" if args.out == None else args.out + "/"
    input_dir = args.project + "/"
    configuration = None
    with open(input_dir + "config") as c:
        configuration = config.parse_config(c.read(), "main")

    if configuration == None:
        complain("Could not parse configuration. Exploding!")
        return
    global site_config
    site_config = configuration

    # Remove trailing slash from url
    if site_config.get("url").endswith("/"):
        site_config.change("url", site_config.get("url")[:-1])

    # Remove trailing slash from subdomain
    if site_config.get("subdomain").endswith("/"):
        site_config.change("subdomain", site_config.get("subdomain")[:-1])

    # Add leading slash to subdomain
    if not site_config.get("subdomain").startswith("/"):
        site_config.change("subdomain", "/" + site_config.get("subdomain"))

    # Set subdomain to nothing if "/"
    if site_config.get("subdomain") == "/":
        site_config.change("subdomain", "")

    categories = get_categories(input_dir)

    # Render navigation
    nav_links: list[tuple[str, str]] = []
    nav_links.append((configuration.get("site-name"), "/"))

    nav_links.extend(
        [(c.name, f"/{c.name}") for c in categories if c.config.get("show-in-header")]
    )

    global nav_rendered
    nav_rendered = render_nav(nav_links)

    # Create output directory
    if not os.path.exists(output_dir):
        os.mkdir(output_dir)

    # Render main category page
    page_content = render_page(input_dir + "pages/index.md", "/")
    with open(output_dir + "index.html", "w") as f:
        render = pretty_format(page_content.render)
        f.write(render)

    for c in categories:
        render_category(c)

    # Copy static assets
    shutil.copytree(input_dir + "assets/", output_dir, dirs_exist_ok=True)

    # Generate rss feeds
    create_feed()


def render_nav(links: list[tuple[str, str]], separator=" ") -> str:
    out = ""
    first = True
    for i in links:
        if first:
            first = False
        else:
            out += separator
        out += f'<a href="{i[1]}">{i[0]}</a>'
    return out


def render_category(category: Category):
    full_in_dir = input_dir + "pages/" + category.name

    if category.config.get("show-in-feed") and not category.config.get("needs-dates"):
        complain(
            f"Category {category.name} must have needs-dates true if show-in-feed is true"
        )
    in_feed = category.config.get("show-in-feed")

    subpages = []
    files = os.listdir(full_in_dir)
    for f in files:
        if os.path.isfile(full_in_dir + f) and f != "index.md" and f.endswith(".md"):
            subpages.append(os.path.splitext(f)[0])

    if not os.path.exists(output_dir + category.name):
        os.mkdir(output_dir + category.name)

    # Sort and render subpages
    subpages_rendered = []
    subpages_rendered.extend(render_page(full_in_dir + p + ".md", p) for p in subpages)

    if category.config.get("needs-dates"):
        for p in subpages_rendered:
            if not "date" in p.metadata:
                complain(f"Post {p.file_path} is missing date metadata")
            if in_feed:
                feed_pages.append(FeedPage(p, category))
        sorter = lambda c: c.metadata["date"]

    else:
        sorter = lambda c: c.metadata["title"]
    subpages_rendered.sort(key=sorter, reverse=True)

    links_text = _get_links_section(category, subpages_rendered)

    # Render main category page
    page_content = render_page(full_in_dir + "index.md", "/")
    page_content.render = page_content.render.replace("{{ links }}", links_text)
    with open(output_dir + category.name + "index.html", "w") as f:
        render = pretty_format(page_content.render)
        f.write(render)


def pretty_format(text: str) -> str:
    soup = bs(text, features="lxml")
    prettyHTML = soup.prettify()
    return prettyHTML


def _get_links_section(category: Category, subpages_rendered: list[Page]) -> str:
    group_by = category.config.get("group-posts")
    if group_by != "year" and group_by != "none":
        complain("invalid group-posts")
    match category.config.get("show-posts"):
        case "list":
            links_text = "<ul>\n"
            last_year = None
            for p in subpages_rendered:
                if not os.path.exists(output_dir + category.name + p.file_path + "/"):
                    os.mkdir(output_dir + category.name + p.file_path + "/")
                with open(
                    output_dir + category.name + p.file_path + "/index.html", "w"
                ) as f:
                    render = pretty_format(p.render)
                    f.write(render)

                if category.config.get("needs-dates"):
                    if group_by == "year":
                        if last_year == None or last_year != p.metadata["date"].year:
                            last_year = p.metadata["date"].year
                            links_text += f"<h2>{last_year}</h2>"
                        links_text += f'<li><a href="{site_config.get("subdomain")}/{category.name}{p.file_path}/">{p.metadata["date"]} - {p.metadata["title"]}</a></li>\n'
                    else:
                        links_text += f'<li><a href="{site_config.get("subdomain")}/{category.name}{p.file_path}/">{p.metadata["date"]} - {p.metadata["title"]}</a></li>\n'
                else:
                    links_text += f'<li><a href="{site_config.get("subdomain")}/{category.name}{p.file_path}/">{p.metadata["title"]}</a></li>\n'
            links_text += "</ul>"
        case "display":
            last_year = None
            links_text = ""
            for p in subpages_rendered:
                if not os.path.exists(output_dir + category.name + p.file_path + "/"):
                    os.mkdir(output_dir + category.name + p.file_path + "/")
                with open(
                    output_dir + category.name + p.file_path + "/index.html", "w"
                ) as f:
                    render = pretty_format(p.render)
                    f.write(render)

                    if category.config.get("needs-dates"):
                        if group_by == "year":
                            if (
                                last_year == None
                                or last_year != p.metadata["date"].year
                            ):
                                last_year = p.metadata["date"].year
                                links_text += f"<h2>{last_year}</h2>"

                            links_text += f"<h3>{p.metadata['date']} - {p.metadata['title']}</h3>\n{p.raw_page_content}\n\n"
                        else:
                            links_text += f"<h2>{p.metadata['date']} - {p.metadata['title']}</h2>\n{p.raw_page_content}\n\n"
                    else:
                        links_text += (
                            f"<h2>{p.metadata['title']}</h2>\n{p.raw_page_content}\n\n"
                        )
        case _:
            complain(
                f"show-posts must be either display or list, found {category.config.get('show-posts')} in {category.name}"
            )

    return links_text


# Only one feed may be created for the website
def create_feed():
    fg = FeedGenerator()
    fg.id(site_config.get("url") + "/")
    fg.title(site_config.get("site-name"))
    fg.author({"name": site_config.get("author")})
    fg.link(
        href=site_config.get("url")
        + site_config.get("subdomain")
        + "/"
        + site_config.get("feed-link"),
        rel="alternate",
    )
    if not os.path.exists(f"{input_dir}assets/{site_config.get('logo-path')}"):
        complain("Logo does not exist")

    fg.logo(site_config.get("url") + "/" + site_config.get("logo-path"))
    fg.subtitle(site_config.get("feed-subtitle"))
    fg.language(site_config.get("language"))

    sorter = lambda p: p.page.metadata["date"]
    feed_pages.sort(key=sorter)
    for p in feed_pages:
        fe = fg.add_entry()
        link = f"{site_config.get('url')}/{p.category.name}{p.page.file_path}/"
        fe.id(link)  # TODO verify this is ok
        fe.title(p.page.metadata["title"])
        fe.link(href=link)

        time = datetime.time(0, 0, 0)  # hr/min/sec
        published = datetime.datetime.combine(p.page.metadata["date"], time)
        tz = pytz.timezone("utc")
        zoned_published = tz.localize(published)
        fe.published(zoned_published)

    fg.link(
        href=site_config.get("url") + site_config.get("subdomain") + "/atom.xml",
        rel="self",
    )
    fg.atom_file(output_dir + "atom.xml")

    # fg.link(href=site_config.get("url") + "/rss.xml", rel="self")
    # fg.rss_file(output_dir + "rss.xml")


def complain(message: str):
    print(message)
    sys.exit()
