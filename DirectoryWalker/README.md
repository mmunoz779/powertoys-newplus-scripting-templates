# DirectoryWalker

A Python scripting template for automating file system traversal and text processing tasks.

## Purpose

DirectoryWalker provides a robust, well-tested foundation for creating scripts that need to:

- Walk directory trees recursively
- Filter files and directories by pattern
- Process file contents with regex-based find/replace
- Handle errors gracefully with comprehensive logging

This template is designed for use with [Microsoft PowerToys' New+](https://github.com/microsoft/PowerToys) functionality
to rapidly scaffold new automation scripts.

## Features

- ✅ Recursive directory traversal with configurable filters
- ✅ Regex-based file content search and replace
- ✅ Comprehensive error handling (Unicode errors, IO errors, platform checks)
- ✅ Multi-level logging (file, stdout, stderr)
- ✅ Command-line argument parsing
- ✅ Platform-specific validation (Windows-only by default)
- ✅ Type hints throughout for better IDE support

## Installation

### Requirements

- Python 3.13+ (tested on Python 3.13.12)
- No external dependencies required (uses standard library only)

### Setup

```bash
# Clone or copy the DirectoryWalker template
cd DirectoryWalker

# Run tests to verify everything works
python -m pytest test_directory_walker.py -v
```

## Usage

### Basic Example

The default script removes null bytes from all files in a directory:

```bash
# Process current directory
python directory_walker.py

# Process specific directory
python directory_walker.py -p /path/to/directory

# Enable verbose mode (opens files in Fleet editor after modification)
python directory_walker.py -p /path/to/directory -v
```

### Customizing for Your Needs

#### Example 1: Remove Trailing Whitespace

```python
import re
import functools
from ScriptUtils import walk_dir


def remove_trailing_whitespace(item, file_filter, search_pattern, replacement, verbose):
  # Use the replace_contents function with your own pattern
  return replace_contents(
          item=item,
          file_filter=file_filter,
          search_pattern=re.compile(r'[ \t]+$', re.MULTILINE),
          replacement='',
          verbose=verbose
          )


# In main():
cleanup = functools.partial(
        remove_trailing_whitespace,
        file_filter=re.compile(r'.*\.(py|js|ts)$'),
        search_pattern=re.compile(r'[ \t]+$', re.MULTILINE),
        replacement='',
        verbose=args.verbose,
        )

walker = walk_dir(path=args.path, callback=cleanup)
```

#### Example 2: Convert Line Endings (CRLF → LF)

```python
# In main():
convert_line_endings = functools.partial(
        replace_contents,
        file_filter=re.compile(r'.*\.(py|sh|md)$'),
        search_pattern=re.compile(r'\r\n'),
        replacement='\n',
        verbose=args.verbose,
        )

walker = walk_dir(path=args.path, callback=convert_line_endings)
```

#### Example 3: Filter by Directory and File Type

```python
from ScriptUtils import walk_dir


def process_item(item):
  print(f"Processing: {item.path}")
  return item


# Only process .log files in directories matching "logs_*"
walker = walk_dir(
        path='/var/application',
        filename_filter=re.compile(r'.*\.log$'),
        directory_filter=re.compile(r'logs_.*'),
        callback=process_item,
        )

for result in walker:
  # Handle results
  pass
```

## Project Structure

```
DirectoryWalker/
├── directory_walker.py      # Main script with example implementation
├── ScriptUtils.py           # Reusable utilities (walk_dir, logging, ItemType)
├── test_directory_walker.py # Comprehensive test suite (30 tests)
└── README.md               # This file
```

### Key Components

- **`directory_walker.py`**: Entry point with example null byte removal
- **`ScriptUtils.py`**: Core utilities
  - `walk_dir()`: Recursive directory traversal with filtering
  - `setup_logging()`: Multi-handler logging configuration
  - `ItemType`: Dataclass representing file/directory items
- **`test_directory_walker.py`**: Full test coverage with 30 unit tests

## API Reference

### `walk_dir(path, filename_filter, directory_filter, callback)`

Walk a directory tree and apply a callback to matching items.

**Parameters:**

- `path` (str | Path): Root directory to start walking
- `filename_filter` (re.Pattern | str): Regex pattern for files (default: matches all)
- `directory_filter` (re.Pattern | str): Regex pattern for directories (default: matches all)
- `callback` (Callable[[ItemType], Any]): Function to apply to each matching item

**Returns:** Generator yielding callback return values

**Example:**

```python
walker = walk_dir(
        path='.',
        filename_filter=re.compile(r'.*\.txt$'),
        callback=lambda item: print(item.path)
        )
list(walker)
```

### `replace_contents(item, file_filter, search_pattern, replacement, verbose)`

Replace text content in a file based on a search pattern.

**Parameters:**

- `item` (ItemType): File item to process
- `file_filter` (re.Pattern): Regex pattern to match filenames
- `search_pattern` (re.Pattern): Regex pattern to search for in file contents
- `replacement` (str): Replacement text
- `verbose` (bool): If True, opens file in Fleet editor after replacement

**Returns:**

- `True` if replacement was performed
- `False` if no changes were made
- `None` if file didn't match filter

### `setup_logging(script_name)`

Configure logging with file, stdout, and stderr handlers.

**Parameters:**

- `script_name` (str): Name used for log file and subdirectory

**Returns:** Configured logger instance

## Testing

Run the comprehensive test suite:

```bash
# Run all tests
python -m pytest test_directory_walker.py -v

# Run specific test class
python -m pytest test_directory_walker.py::TestWalkDir -v

# Run with coverage report
python -m pytest test_directory_walker.py --cov=directory_walker --cov=ScriptUtils --cov-report=term-missing
```

### Test Coverage

- ✅ `replace_contents`: Error handling, filtering, verbose mode (6 tests)
- ✅ `walk_dir`: Filters, validation, skip branches (11 tests)
- ✅ `setup_logging`: Handler creation, error handling (2 tests)
- ✅ `main`: Integration, verbose mode (2 tests)
- ✅ `init`: Execution order, platform check, argument parsing (6 tests)
- ✅ `check_platform`: Platform validation (3 tests)

## Platform Support

By default, this script is configured for **Windows only** due to the Fleet editor integration in verbose mode. The
platform check can be modified in `check_platform()`:

```python
def check_platform() -> None:
  """Verify platform compatibility at script startup."""
  if platform.system() != "Windows":
    raise OSError(
            f"This script is designed for Windows platforms only. "
            f"Current platform: {platform.system()}. "
            f"The 'fleet' editor command used in verbose mode is Windows-specific."
            )
```

To support other platforms, modify or remove this check and update the verbose mode editor command.

## Development Notes

### AI Assistance

This project was developed with AI assistance (Claude) and verified by a human developer. All code follows strict coding
standards including:

- Explicit type hints throughout
- Comprehensive docstrings
- Comment blocks explaining code logic
- Error handling with detailed logging
- 30+ unit tests with full coverage

### Coding Standards

See `.aiassistant/rules/CodingStandards.md` for complete guidelines. Key highlights:

- Variables minimum 3 characters (except `fp` for file pointer)
- All functions have docstrings
- All code blocks have explanatory comments
- Comprehensive error handling
- Platform-specific code must validate platform and raise detailed exceptions
- Test cases must verify side effects with assert statements

## Contributing

When extending this template:

1. Follow the established coding standards
2. Add comments above all code blocks
3. Write unit tests for new functionality
4. Update type hints
5. Verify no security vulnerabilities (check against CVEs)
6. Run the test suite before committing

## License

This is a template project intended for personal use and automation tasks. Modify freely for your needs.

## Use with PowerToys New+

1. Place the `DirectoryWalker` folder in your PowerToys New+ templates directory
2. Configure New+ to recognize the template
3. Right-click in Windows Explorer → New+ → DirectoryWalker
4. Customize the generated script for your specific task

## Troubleshooting

### Import Errors

Ensure you're running from the DirectoryWalker directory or add it to your Python path:

```bash
cd DirectoryWalker
python directory_walker.py
```

### Permission Errors

Run with appropriate permissions when modifying system files:

```bash
# Windows (Run as Administrator if needed)
python directory_walker.py -p C:\System\Path
```

### Encoding Errors

Binary files will raise `UnicodeDecodeError`. Use `file_filter` to exclude them:

```python
file_filter = re.compile(r'.*\.(txt|py|md|json)$')  # Only process text files
```

## Examples Repository

For more examples and use cases, see the parent Templates directory which contains additional automation scripts and
patterns.

---

**Quick Start:**

```bash
# 1. Navigate to the template directory
cd DirectoryWalker

# 2. Run tests to verify setup
python -m pytest test_directory_walker.py -v

# 3. Try the example script
python directory_walker.py -p . -v

# 4. Customize for your needs!
```
