import argparse

from ska.config import get_settings
from ska.index.ingest import ingest_documents


def main() -> None:
    parser = argparse.ArgumentParser(description="Build vector index and section store")
    parser.add_argument(
        "--chunk-level",
        choices=["chapter", "subsection", "both"],
        default=None,
        help="Chunking strategy for employee handbook",
    )
    args = parser.parse_args()
    settings = get_settings()
    mode = args.chunk_level or settings.search_chunk_level
    docs, chunks = ingest_documents(settings, chunk_level_mode=mode)
    print(f"Indexed {docs} documents, {chunks} chunks (mode={mode})")


if __name__ == "__main__":
    main()