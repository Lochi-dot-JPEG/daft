import sys


class Config:
    def __init__(self, type: str):
        self.values: dict[str, str] = {}
        match type:
            case "main":
                self.valid_keys = MAIN_KEYS
            case "category":
                self.valid_keys = CATEGORY_KEYS

    def add(self, key: str, value: str):
        if key not in self.valid_keys:
            print("Key " + key + " not a valid keys")
            sys.exit()
        if key in self.values:
            print(key + " listed twice.")
            sys.exit()
        if key in BOOLEAN_KEYS:
            match value:
                case "true" | "false":
                    pass
                case a:
                    print(f"{key} must be true or false, found {a}")
                    sys.exit()
        else:
            match value:
                case "true" | "false":
                    print(f"{key} must not be true or false")
                    sys.exit()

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
    "url",  # should include https:// and no trailing slash TODO verify
    "footer-text",
    "author",
    "language",
    "logo-path",  # TODO verify this exists
    "feed-link",  # TODO remove this when each subpage may have its own feed
    "feed-subtitle",
]

CATEGORY_KEYS = [
    "list-posts",
    # "group-posts",  # TODO unimplemented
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
