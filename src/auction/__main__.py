import logging
import sys

from .config import ConfigError, load_settings
from .instagram import InstagramError
from .pipeline import run


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(message)s", datefmt="%H:%M:%S")
    for name in ("httpx", "urllib3"):
        logging.getLogger(name).setLevel(logging.WARNING)
    try:
        run(load_settings())
    except (ConfigError, InstagramError) as error:
        logging.error("%s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
