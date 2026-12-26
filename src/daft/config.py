import sys


class Config:
    def __init__(self, type: str):
        self.values: dict[str, str] = {}
        match type:
            case "main":
                self.valid_keys = MAIN_KEYS
            case "category":
                self.valid_keys = CATEGORY_KEYS

    def change(self, key: str, value: str):
        if key not in self.values:
            config_complain(key + " does not exist, can not be changed.")
        self.values[key] = value

    def add(self, key: str, value: str):
        if key not in self.valid_keys:
            config_complain("Key " + key + " not a valid keys")
        if key in self.values:
            config_complain(key + " listed twice.")
        if key in BOOLEAN_KEYS:
            match value:
                case "true" | "false":
                    pass
                case a:
                    config_complain(f"{key} must be true or false, found {a}")
        else:
            match value:
                case "true" | "false":
                    config_complain(f"{key} must not be true or false")

        self.values[key] = value

    def get(self, key: str):
        match self.values[key]:
            case "true":
                return True
            case "false":
                return False
            case _:
                return self.values[key]

    def has_all_keys(self) -> bool:
        for key in self.valid_keys:
            if key not in self.values:
                print("Configuration missing key " + key)
                return False
        return True


MAIN_KEYS = [
    "site-name",  # text representation of your site's name (not the url)
    "subdomain",  # The subdomain after the url. It should also be included in the main url
    "url",  # should include https://
    "author",
    "language",
    "logo-path",
    "feed-link",  # leave blank to link to home page
    "feed-subtitle",
    "default-layout",
]

CATEGORY_KEYS = [
    "list-posts",
    "show-posts",  # list/display
    "group-posts",  # year/none
    "needs-dates",
    "show-in-header",
    "show-in-feed",
]


BOOLEAN_KEYS = [
    "list-posts",
    "needs-dates",
    "show-in-header",
    "show-in-feed",
]


def parse_config(file: str, type: str) -> Config | None:
    config = Config(type)
    lines = file.splitlines()
    for line in lines:
        split = line.split(None, 1)
        if len(split) == 1:
            print("Add a value for " + split[0])
            continue
        if len(split) < 2:
            continue
        config.add(split[0], split[1])

    if not config.has_all_keys():
        print("Missing keys")
        return None

    return config


def config_complain(message: str):
    print("config error: " + message)
    sys.exit()
