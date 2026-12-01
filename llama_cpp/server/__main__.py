"""Advanced llama.cpp server entry point.

The legacy Python Standard server has been removed. This compatibility
module keeps ``python -m llama_cpp.server`` as the familiar command while
delegating directly to the Advanced server implementation.
"""

from .server import main


if __name__ == "__main__":
    main()
