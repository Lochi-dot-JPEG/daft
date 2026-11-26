#!/bin/python3

import argparse
import feedgen
import sys

import config

parser = argparse.ArgumentParser(description="A static site generator")

parser.add_argument("project")
parser.add_argument(
    "-o",
    "--out",
)


def build():
    pass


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


args = parser.parse_args()
main(args)
