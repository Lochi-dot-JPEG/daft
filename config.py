class Config:
    site_name = ""
    footer_text = ""


def parse_config(file: str) -> Config | None:
    config = Config()
    lines = file.splitlines()
    for line in lines:
        if line.startswith("site-name"):
            config.site_name = line.split(None, 1)[1]
        if line.startswith("footer-text"):
            config.footer_text = line.split(None, 1)[1]

    if config.site_name == "" or config.footer_text == "":
        print("Missing key")
        return None

    return config
