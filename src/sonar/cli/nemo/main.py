"""nemo entry point"""
import logging
import os
from dotenv import load_dotenv
from sonar.cli.nemo.utils import dotenv_file
from sonar.cli.nemo.utils import redact_args_for_logging
from sonar.cli.nemo import parsers
from sonar.utils.logging import LOGFORMAT


def main(args=None):
    parser = parsers.nemo.nemo
    args = parser.parse_args(args)
    setup(args)
    args.func(args)

def setup(args):
    """setup env and logging"""
    dotenv_path = getattr(args, 'env', os.environ.get("NEMO_ENV", dotenv_file()))
    loaded = load_dotenv(dotenv_path)
    override = load_dotenv(override=True)
    log_level = getattr(args, 'verbose', 0)
    if log_level == 1:
        logging.basicConfig(level=logging.INFO, format=LOGFORMAT)
    elif log_level == 2: 
        logging.basicConfig(level=logging.DEBUG, format=LOGFORMAT)
    else:
        logging.basicConfig(level=logging.WARNING, format=LOGFORMAT)
    logging.getLogger(__name__).debug(redact_args_for_logging(args))
    logging.getLogger(__name__).info(f"dotenv={dotenv_path} loaded={loaded} override={override}")


if __name__ == "__main__":
    main()
    