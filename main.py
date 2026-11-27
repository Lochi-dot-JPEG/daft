#!/bin/python3

import argparse
import feedgen
import sys
import config
import os
import subprocess
import yaml

parser = argparse.ArgumentParser(description="A static site generator")

parser.add_argument("project")
parser.add_argument(
    "-o",
    "--out",
)

REQUIRED_TAGS = ["title", "template"]


def build():
    pass


class Page:
    def __init__(self):
        pass


def get_categories(input_dir: str) -> list[str]:
    categories = []
    pages_directory = input_dir + "pages/"
    pages_root = os.listdir(pages_directory)
    for p in pages_root:
        if os.path.isdir(pages_directory + p):
            categories.append(p)
    return categories


def render_page(input_dir: str, file_path: str) -> str | None:
    if not os.path.exists(file_path):
        print("File " + file_path + " does not exist")
        return None
    try:
        process = subprocess.run(
            ["lowdown", file_path], check=True, capture_output=True
        )
        page_content = process.stdout.decode()
    except subprocess.CalledProcessError, FileNotFoundError:
        print("Lowdown faced an error. Is it installed?")
        return None

    with open(file_path) as f:
        raw_content = f.read()
        metadata_split = raw_content.split("---\n")
        print(len(metadata_split))
        if len(metadata_split) < 3:
            print("Missing metadata")
            return None

        data = yaml.safe_load(metadata_split[1])

        for t in REQUIRED_TAGS:
            if not t in data:
                print("Metadata of " + file_path + " missing key: " + t)
                return None
        print(data)

    # Render into template
    template = data["template"]
    with open(input_dir + "templates/" + template) as t:
        rendered = t.read()

    if not "{{ content }}" in rendered:
        print("No {{ content }} found in " + template)
    rendered = rendered.replace("{{ content }}", page_content)

    # Replace directives
    title = data["title"]
    rendered = rendered.replace("{{ title }}", title)

    print(rendered)

    return rendered


def main(args):
    output_directory = "out/" if args.out == None else args.out + "/"
    input_directory = args.project + "/"
    configuration = None
    with open(input_directory + "config") as c:
        configuration = config.parse_config(c.read())

    if configuration == None:
        print("Could not parse configuration. Exploding!")
        sys.exit()

    print("Site name is " + configuration.get_value("site-name"))
    print("Footer text is " + configuration.get_value("footer-text"))

    pages = get_categories(input_directory)

    # Generate home page

    print(input_directory + "index.md")
    page_content = render_page(input_directory, input_directory + "pages/index.md")
    if page_content is str:
        print("created " + page_content)


# Generate each category


args = parser.parse_args()
main(args)
