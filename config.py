class Config:
    def __init__(self):
        self.values: dict[str, str] = {}

    def add_value(self, key: str, value: str):
        if key not in KEYS:
            print("Key " + key + " not a valid keys")
            return
        if key in self.values:
            print(key + " listed twice.")
            return
        self.values[key] = value

    def get_value(self, key: str) -> str:
        return self.values[key]

    def has_all_values(self) -> bool:
        for key in KEYS:
            if key not in self.values:
                print("Configuration missing key" + key)
                return False
        return True


KEYS = [
    "site-name",
    "footer-text",
]


def parse_config(file: str) -> Config | None:
    config = Config()
    lines = file.splitlines()
    for line in lines:
        split = line.split(None, 1)
        if len(split) == 1:
            print("Add a value for " + split[0])
            continue
        if len(split) < 2:
            continue
        config.add_value(split[0], split[1])

    if not config.has_all_values():
        print("Missing keys")
        return None

    return config
