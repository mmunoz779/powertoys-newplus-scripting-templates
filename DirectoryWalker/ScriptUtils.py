import logging
import os
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, AnyStr, Callable, Generator, Literal


@dataclass(frozen=True)
class ItemType:
    """
    Represents a file or directory item encountered during directory traversal.

    Attributes:
        basedir: The parent directory containing this item.
        name: The name of the file or directory (without the full path).
        path: The complete path to the item.
        item_type: The type of item, either "Directory" or "File".
    """
    basedir: Path
    name: str
    path: Path
    item_type: Literal["Directory"] | Literal["File"]


def setup_logging(script_name: str) -> logging.Logger:
    """
    Configure and initialize logging with multiple handlers for file and console output.

    Creates a logging directory structure and sets up three handlers:
    - File handler: Logs all DEBUG level and above messages to a timestamped log file
    - Stdout handler: Logs INFO level and above messages to standard output
    - Stderr handler: Logs ERROR level and above messages to standard error

    The log file is created in a directory structure: {LOGGING_DIR}/ScriptLogs/{script_name}/
    with a filename format: script_MMM_DD_YYYY_HH_MM_SS_AM/PM.log

    :param script_name: Name of the script, used to organize log files in subdirectories.
    :return: Configured logger instance with all handlers attached.
    :raises OSError: If the logging directory cannot be created.
    """
    handlers: list[logging.Handler] = []

    # Determine the logging directory from the environment or use the current directory
    logging_dir_base: Path = Path(os.getenv("LOGGING_DIR", "."))
    logging_dir: Path = logging_dir_base.joinpath("ScriptLogs", script_name)

    # Create logging directory structure
    try:
        logging_dir.mkdir(parents=True, exist_ok=True)
    except OSError as ose:
        # Handle directory creation errors, throw up for the caller to handle
        raise OSError(f"Failed to create logging directory {logging_dir}: {ose}") from ose

    # Generate timestamped log filename
    now = datetime.now()
    log_filename = Path(
            f"{logging_dir}/script_{now.strftime('%b')}_{now.strftime('%d')}_{now.strftime('%Y')}_"
            f"{now.strftime('%I')}_{now.strftime('%M')}_{now.strftime('%S')}_{now.strftime('%p')}.log",
            )

    # Create and configure the file handler for DEBUG level logging
    file_handler = logging.FileHandler(log_filename)
    file_handler.setLevel(logging.DEBUG)
    handlers.append(file_handler)

    # Create and configure stdout handler for INFO level logging
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(logging.INFO)
    handlers.append(stdout_handler)

    # Create and configure stderr handler for ERROR level logging
    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setLevel(logging.ERROR)
    handlers.append(stderr_handler)

    # Configure root logger with all handlers
    logger = logging.getLogger()
    for handler in handlers:
        handler.setFormatter(
                logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s"),
                )
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG)

    return logger


def walk_dir(
        path: str | Path,
        filename_filter: re.Pattern[AnyStr] | str = re.compile(r".*"),
        directory_filter: re.Pattern[AnyStr] | str = re.compile(r".*"),
        callback: Callable[[ItemType], Any] = lambda *_: None,
        ) -> Generator[Any, None, None]:
    """
    Walk a directory tree and apply a callback to matching files and directories.

    :rtype: Generator[Any, None, None]
    :param path: Root directory path to start walking from. Can be a string or Path object.
    :param filename_filter: Regex pattern (compiled or string) to filter files. Only files matching
                           this pattern will have the callback applied. Defaults to matching all files.
    :param directory_filter: Regex pattern (compiled or string) to filter directories. Only directories
                            matching this pattern will have the callback applied. Defaults to matching all directories.
    :param callback: Function to apply to each matching ItemType. Should accept an ItemType object and
                    return any value. Defaults to a no-op lambda.
    :return: Generator yielding the return values from the callback function for each matching item.
    :raises TypeError: If path is not str or Path, filters are not Pattern or str, or callback is not callable.
    :raises NotADirectoryError: If the provided path is not a valid directory.
    """
    logger = logging.getLogger()

    # Validate input parameter types
    if not isinstance(path, (str, Path)):
        raise TypeError(f"Expected str or Path, got {type(path)}")
    elif not os.path.isdir(path):
        raise NotADirectoryError(f"Path {path} is not a directory")
    elif not isinstance(filename_filter, (re.Pattern, str)):
        raise TypeError(f"Expected re.Pattern or str, got {type(filename_filter)}")
    elif not isinstance(directory_filter, (re.Pattern, str)):
        raise TypeError(f"Expected re.Pattern or str, got {type(directory_filter)}")
    elif not callable(callback):
        raise TypeError(f"Expected callable, got {type(callback)}")

    # Walk through the directory tree
    for dirpath, dirnames, filenames in os.walk(Path(path).absolute()):
        logger.debug(f"Walking over {dirpath=} and found {dirnames=} {filenames=}")

        # Process all files in the current directory
        for filename in filenames:
            # Create ItemType object for the file
            item = ItemType(
                    basedir=Path(dirpath),
                    path=Path(f"{dirpath}/{filename}"),
                    name=filename,
                    item_type="File",
                    )

            # Check if the file matches the filter pattern
            if (isinstance(filename_filter, str) and re.match(filename_filter, filename) is not None) \
                    or (isinstance(filename_filter, re.Pattern) and filename_filter.match(filename) is not None):
                yield callback(item)
            else:
                logger.debug(f"Skipping file {item.path}")

        # Process all directories in the current directory
        for dirname in dirnames:
            # Create ItemType object for the directory
            item = ItemType(
                    basedir=Path(dirpath),
                    path=Path(f"{dirpath}/{dirname}"),
                    name=dirname,
                    item_type="Directory",
                    )

            # Check if the directory matches the filter pattern
            if (isinstance(directory_filter, str) and re.match(directory_filter, dirname) is not None) \
                    or (isinstance(directory_filter, re.Pattern) and directory_filter.match(dirname) is not None):
                yield callback(item)
            else:
                logger.debug(f"Skipping directory {item.path}")
