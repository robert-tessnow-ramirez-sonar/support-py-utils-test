"""script to check the server ID based on JDBC URL

Usage: nemo run jdbc_server_id <jdbc_url>"""
import sys
import zlib


def main(*args):
    return print(__doc__) if not any(args) else print(
        "{:X}-xxxxxxxxxxxxxxxxxxxx".format(zlib.crc32(args[0].lower().encode("utf-8")))
    )

if __name__ == "__main__":
    main(*sys.argv[1:])
