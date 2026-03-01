import argparse
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from directory_walker import check_platform, init, main, replace_contents
from ScriptUtils import ItemType, setup_logging, walk_dir


# Base test class that patches LOGGING_DIR to prevent ScriptLogs creation in current directory
class BaseTestCase(unittest.TestCase):
    """Base test case that patches logging directory for all tests."""

    @classmethod
    def setUpClass(cls) -> None:
        """Set up class-level patches before any tests run."""
        # Patch LOGGING_DIR environment variable to use system temp directory
        cls.env_patcher = patch.dict(os.environ, {"LOGGING_DIR": tempfile.gettempdir()})
        cls.env_patcher.start()
        setup_logging("test_script")

    @classmethod
    def tearDownClass(cls) -> None:
        """Clean up class-level patches after all tests complete."""
        # Stop the environment variable patch
        cls.env_patcher.stop()


class TestReplaceContents(BaseTestCase):
    """Test cases for the replace_contents function."""

    def setUp(self) -> None:
        """Set up test fixtures before each test method."""
        # Create a temporary directory for testing
        self.test_dir = tempfile.mkdtemp()
        self.test_file_path = Path(self.test_dir) / "test_file.txt"

    def tearDown(self) -> None:
        """Clean up test fixtures after each test method."""
        # Remove temporary test files and directory
        if self.test_file_path.exists():
            self.test_file_path.unlink()
        if Path(self.test_dir).exists():
            os.rmdir(self.test_dir)

    def test_replace_contents_with_matching_filter(self) -> None:
        """Test that content is replaced when file matches the filter."""
        # Create test file with null bytes
        self.test_file_path.write_text("Hello\x00World\x00", encoding="utf-8")

        # Create ItemType for the test file
        item = ItemType(
                basedir=Path(self.test_dir),
                name="test_file.txt",
                path=self.test_file_path,
                item_type="File",
                )

        # Test replace_contents function
        result = replace_contents(
                item=item,
                file_filter=re.compile(r".*\.txt"),
                search_pattern=re.compile(r'\x00'),
                replacement="",
                verbose=False,
                )

        # Verify replacement occurred
        self.assertTrue(result)
        content = self.test_file_path.read_text(encoding="utf-8")
        self.assertEqual(content, "HelloWorld")
        self.assertNotIn("\x00", content)

    def test_replace_contents_with_non_matching_filter(self) -> None:
        """Test that content is not replaced when file doesn't match the filter."""
        # Create test file
        self.test_file_path.write_text("Hello\x00World", encoding="utf-8")

        # Create ItemType for the test file
        item = ItemType(
                basedir=Path(self.test_dir),
                name="test_file.txt",
                path=self.test_file_path,
                item_type="File",
                )

        # Test replace_contents with non-matching filter
        result = replace_contents(
                item=item,
                file_filter=re.compile(r".*\.py"),
                search_pattern=re.compile(r'\x00'),
                replacement="",
                verbose=False,
                )

        # Verify no replacement occurred
        self.assertIsNone(result)
        content = self.test_file_path.read_text(encoding="utf-8")
        self.assertEqual(content, "Hello\x00World")

    def test_replace_contents_no_match_in_content(self) -> None:
        """Test that function returns False when pattern is not found in content."""
        # Create test file without null bytes
        self.test_file_path.write_text("HelloWorld", encoding="utf-8")

        # Create ItemType for the test file
        item = ItemType(
                basedir=Path(self.test_dir),
                name="test_file.txt",
                path=self.test_file_path,
                item_type="File",
                )

        # Test replace_contents function
        result = replace_contents(
                item=item,
                file_filter=re.compile(r".*\.txt"),
                search_pattern=re.compile(r'\x00'),
                replacement="",
                verbose=False,
                )

        # Verify no replacement occurred but file was processed
        self.assertFalse(result)
        content = self.test_file_path.read_text(encoding="utf-8")
        self.assertEqual(content, "HelloWorld")

    def test_replace_contents_unicode_decode_error(self) -> None:
        """Test that UnicodeDecodeError is raised and re-raised for binary files."""
        # Create binary file
        self.test_file_path.write_bytes(b'\x80\x81\x82\x83')

        # Create ItemType for the test file
        item = ItemType(
                basedir=Path(self.test_dir),
                name="test_file.txt",
                path=self.test_file_path,
                item_type="File",
                )

        # Test replace_contents function with binary file
        with self.assertRaises(UnicodeDecodeError):
            replace_contents(
                    item=item,
                    file_filter=re.compile(r".*\.txt"),
                    search_pattern=re.compile(r'\x00'),
                    replacement="",
                    verbose=False,
                    )

    def test_replace_contents_io_error(self) -> None:
        """Test that IOError is raised and re-raised when file cannot be accessed."""
        # Create ItemType for a non-existent file
        non_existent_path = Path(self.test_dir) / "nonexistent.txt"
        item = ItemType(
                basedir=Path(self.test_dir),
                name="nonexistent.txt",
                path=non_existent_path,
                item_type="File",
                )

        # Test replace_contents function with non-existent file
        with self.assertRaises(IOError):
            replace_contents(
                    item=item,
                    file_filter=re.compile(r".*\.txt"),
                    search_pattern=re.compile(r'\x00'),
                    replacement="",
                    verbose=False,
                    )

    @patch('directory_walker.os.system')
    def test_replace_contents_verbose_mode(self, mock_system: MagicMock) -> None:
        """Test that Fleet editor is opened when verbose mode is enabled."""
        # Create test file with null bytes
        self.test_file_path.write_text("Hello\x00World", encoding="utf-8")

        # Create ItemType for the test file
        item = ItemType(
                basedir=Path(self.test_dir),
                name="test_file.txt",
                path=self.test_file_path,
                item_type="File",
                )

        # Test replace_contents with verbose mode enabled
        result = replace_contents(
                item=item,
                file_filter=re.compile(r".*\.txt"),
                search_pattern=re.compile(r'\x00'),
                replacement="",
                verbose=True,
                )

        # Verify replacement occurred and Fleet was called
        self.assertTrue(result)
        mock_system.assert_called_once_with(f'fleet "{self.test_file_path}"')


class TestWalkDir(BaseTestCase):
    """Test cases for the walk_dir function."""

    def setUp(self) -> None:
        """Set up test fixtures before each test method."""
        # Create temporary directory structure for testing
        self.test_dir = tempfile.mkdtemp()
        self.sub_dir = Path(self.test_dir) / "subdir"
        self.sub_dir.mkdir()

        # Create test files
        (Path(self.test_dir) / "file1.txt").write_text("content1")
        (Path(self.test_dir) / "file2.py").write_text("content2")
        (self.sub_dir / "file3.txt").write_text("content3")

    def tearDown(self) -> None:
        """Clean up test fixtures after each test method."""
        # Remove temporary test files and directories
        for file_path in Path(self.test_dir).rglob("*"):
            if file_path.is_file():
                file_path.unlink()

        if self.sub_dir.exists():
            self.sub_dir.rmdir()
        if Path(self.test_dir).exists():
            Path(self.test_dir).rmdir()

    def test_walk_dir_with_file_filter(self) -> None:
        """Test that walk_dir correctly filters files based on filename pattern."""
        # Create callback to collect matched items
        matched_items = []

        def callback(item: ItemType) -> ItemType:
            matched_items.append(item)
            return item

        # Walk directory with .txt file filter
        list(walk_dir(
                path=self.test_dir,
                filename_filter=re.compile(r".*\.txt"),
                callback=callback,
                ))

        # Verify only .txt files were matched
        file_items = [item for item in matched_items if item.item_type == "File"]
        self.assertEqual(len(file_items), 2)
        for item in file_items:
            self.assertTrue(item.name.endswith(".txt"))

    def test_walk_dir_with_invalid_path(self) -> None:
        """Test that walk_dir raises NotADirectoryError for invalid path."""
        # Test with non-existent directory
        with self.assertRaises(NotADirectoryError):
            list(walk_dir(path="/nonexistent/path", callback=lambda x: x))

    def test_walk_dir_with_invalid_filter_type(self) -> None:
        """Test that walk_dir raises TypeError for invalid filter type."""
        # Test with invalid filename filter type
        with self.assertRaises(TypeError):
            list(walk_dir(
                    path=self.test_dir,
                    filename_filter=123,
                    callback=lambda x: x,
                    ))

    def test_walk_dir_with_string_filename_filter(self) -> None:
        """Test that walk_dir accepts string patterns for filename filtering."""
        # Create callback to collect matched items
        matched_items = []

        def callback(item: ItemType) -> ItemType:
            matched_items.append(item)
            return item

        # Walk directory with string filename filter
        list(walk_dir(
                path=self.test_dir,
                filename_filter=r".*\.txt",
                callback=callback,
                ))

        # Verify only .txt files were matched
        file_items = [item for item in matched_items if item.item_type == "File"]
        self.assertEqual(len(file_items), 2)
        for item in file_items:
            self.assertTrue(item.name.endswith(".txt"))

    def test_walk_dir_with_string_directory_filter(self) -> None:
        """Test that walk_dir accepts string patterns for directory filtering."""
        # Create callback to collect matched items
        matched_items = []

        def callback(item: ItemType) -> ItemType:
            matched_items.append(item)
            return item

        # Walk directory with string directory filter
        list(walk_dir(
                path=self.test_dir,
                directory_filter=r"subdir",
                callback=callback,
                ))

        # Verify only matching directories were matched
        dir_items = [item for item in matched_items if item.item_type == "Directory"]
        self.assertEqual(len(dir_items), 1)
        self.assertEqual(dir_items[0].name, "subdir")

    def test_walk_dir_with_directory_filter(self) -> None:
        """Test that walk_dir correctly filters directories based on pattern."""
        # Create callback to collect matched items
        matched_items = []

        def callback(item: ItemType) -> ItemType:
            matched_items.append(item)
            return item

        # Walk directory with directory filter
        list(walk_dir(
                path=self.test_dir,
                directory_filter=re.compile(r"subdir"),
                callback=callback,
                ))

        # Verify only matching directories were matched
        dir_items = [item for item in matched_items if item.item_type == "Directory"]
        self.assertEqual(len(dir_items), 1)
        self.assertEqual(dir_items[0].name, "subdir")

    def test_walk_dir_with_non_callable_callback(self) -> None:
        """Test that walk_dir raises TypeError when callback is not callable."""
        # Test with non-callable callback
        with self.assertRaises(TypeError):
            list(walk_dir(
                    path=self.test_dir,
                    callback="not_a_function",
                    ))

    def test_walk_dir_with_invalid_path_type(self) -> None:
        """Test that walk_dir raises TypeError for invalid path type."""
        # Test with invalid path type
        with self.assertRaises(TypeError):
            list(walk_dir(
                    path=123,
                    callback=lambda x: x,
                    ))

    def test_walk_dir_with_invalid_directory_filter_type(self) -> None:
        """Test that walk_dir raises TypeError for invalid directory filter type."""
        # Test with invalid directory filter type
        with self.assertRaises(TypeError):
            list(walk_dir(
                    path=self.test_dir,
                    directory_filter=123,
                    callback=lambda x: x,
                    ))

    @patch('ScriptUtils.logging.getLogger')
    def test_walk_dir_skips_non_matching_directory(self, mock_get_logger: MagicMock) -> None:
        """Test that walk_dir skips directories that don't match the filter and logs it."""
        # Setup mock logger
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        # Create callback to collect matched items
        matched_items = []

        def callback(item: ItemType) -> ItemType:
            matched_items.append(item)
            return item

        # Walk directory with filter that won't match "subdir"
        list(walk_dir(
                path=self.test_dir,
                directory_filter=re.compile(r"nonexistent_dir"),
                callback=callback,
                ))

        # Verify no directories were matched
        dir_items = [item for item in matched_items if item.item_type == "Directory"]
        self.assertEqual(len(dir_items), 0)

        # Verify logger.debug was called with skip message for the subdir
        debug_calls = mock_logger.debug.call_args_list
        skip_calls = [call for call in debug_calls if "Skipping directory" in str(call)]
        self.assertGreater(len(skip_calls), 0, "Expected at least one 'Skipping directory' debug log")

        # Verify the skip message contains the subdir path
        skip_messages = [str(call) for call in skip_calls]
        found_subdir_skip = any("subdir" in msg for msg in skip_messages)
        self.assertTrue(found_subdir_skip, "Expected to find 'subdir' in skip messages")

    @patch('ScriptUtils.logging.getLogger')
    def test_walk_dir_skips_non_matching_files(self, mock_get_logger: MagicMock) -> None:
        """Test that walk_dir skips files that don't match the filter and logs it."""
        # Setup mock logger
        mock_logger = MagicMock()
        mock_get_logger.return_value = mock_logger

        # Create callback to collect matched items
        matched_items = []

        def callback(item: ItemType) -> ItemType:
            matched_items.append(item)
            return item

        # Walk directory with filter that only matches .py files (won't match .txt files)
        list(walk_dir(
                path=self.test_dir,
                filename_filter=re.compile(r".*\.py$"),
                callback=callback,
                ))

        # Verify only .py files were matched (should be 1: file2.py)
        file_items = [item for item in matched_items if item.item_type == "File"]
        self.assertEqual(len(file_items), 1)
        self.assertTrue(file_items[0].name.endswith(".py"))

        # Verify logger.debug was called with skip message for .txt files
        debug_calls = mock_logger.debug.call_args_list
        skip_calls = [call for call in debug_calls if "Skipping file" in str(call)]
        self.assertGreater(len(skip_calls), 0, "Expected at least one 'Skipping file' debug log")

        # Verify the skip message contains at least one .txt file
        skip_messages = [str(call) for call in skip_calls]
        found_txt_skip = any(".txt" in msg for msg in skip_messages)
        self.assertTrue(found_txt_skip, "Expected to find '.txt' files in skip messages")


class TestSetupLogging(BaseTestCase):
    """Test cases for the setup_logging function."""

    @patch('ScriptUtils.logging.FileHandler')
    @patch('ScriptUtils.Path.mkdir')
    def test_setup_logging_creates_handlers(self, mock_mkdir: MagicMock, mock_file_handler: MagicMock) -> None:
        """Test that setup_logging creates all required handlers."""
        # Call setup_logging with mocked directory and file handler
        logger = setup_logging("test_script")

        # Verify logger was created and configured
        self.assertIsNotNone(logger)
        self.assertEqual(logger.level, 10)  # DEBUG level

        # Verify directory creation was attempted
        mock_mkdir.assert_called_once()

    @patch('ScriptUtils.Path.mkdir')
    def test_setup_logging_directory_creation_error(self, mock_mkdir: MagicMock) -> None:
        """Test that setup_logging raises OSError when directory creation fails."""
        # Mock mkdir to raise OSError
        mock_mkdir.side_effect = OSError("Permission denied")

        # Verify OSError is raised
        with self.assertRaises(OSError) as context:
            setup_logging("test_script")

        # Verify error message contains details
        self.assertIn("Failed to create logging directory", str(context.exception))


class TestMain(BaseTestCase):
    """Test cases for the main function."""

    def setUp(self) -> None:
        """Set up test fixtures before each test method."""
        # Create temporary directory structure for testing
        self.test_dir = tempfile.mkdtemp()
        self.test_file1 = Path(self.test_dir) / "file1.txt"
        self.test_file2 = Path(self.test_dir) / "file2.txt"
        self.test_file1.write_text("Hello\x00World", encoding="utf-8")
        self.test_file2.write_text("Test\x00Data", encoding="utf-8")

        # Clear any existing logger handlers to prevent MagicMock issues
        import logging
        logger = logging.getLogger()
        logger.handlers.clear()
        setup_logging("test_main")

    def tearDown(self) -> None:
        """Clean up test fixtures after each test method."""
        # Remove temporary test files and directory
        for file_path in Path(self.test_dir).rglob("*"):
            if file_path.is_file():
                file_path.unlink()

        if Path(self.test_dir).exists():
            Path(self.test_dir).rmdir()

    def test_main_processes_directory(self) -> None:
        """Test that main function processes files in a directory."""
        # Create arguments with test directory
        args = argparse.Namespace(path=self.test_dir, verbose=False)

        # Call main function
        main(args)

        # Verify null bytes were removed from files
        content1 = self.test_file1.read_text(encoding="utf-8")
        content2 = self.test_file2.read_text(encoding="utf-8")
        self.assertEqual(content1, "HelloWorld")
        self.assertEqual(content2, "TestData")

    def test_main_with_verbose_mode(self) -> None:
        """Test that main function works with verbose mode enabled."""
        # Create arguments with test directory and verbose mode
        args = argparse.Namespace(path=self.test_dir, verbose=True)

        # Mock os.system to prevent actual Fleet editor calls
        with patch('directory_walker.os.system') as mock_system:
            # Call main function
            main(args)

            # Verify Fleet was called for modified files
            self.assertEqual(mock_system.call_count, 2)


class TestInit(BaseTestCase):
    """Test cases for the init function."""

    @patch('directory_walker.main')
    @patch('directory_walker.argparse.ArgumentParser.parse_args')
    @patch('directory_walker.setup_logging')
    @patch('directory_walker.check_platform')
    def test_init_calls_check_platform(
            self,
            mock_check_platform: MagicMock,
            mock_setup_logging: MagicMock,
            mock_parse_args: MagicMock,
            mock_main: MagicMock,
            ) -> None:
        """Test that init function calls check_platform."""
        # Setup mock arguments
        mock_parse_args.return_value = argparse.Namespace(path=".", verbose=False)

        # Call init function
        init()

        # Verify check_platform was called
        mock_check_platform.assert_called_once()

    @patch('directory_walker.main')
    @patch('directory_walker.argparse.ArgumentParser.parse_args')
    @patch('directory_walker.setup_logging')
    @patch('directory_walker.check_platform')
    def test_init_calls_setup_logging(
            self,
            mock_check_platform: MagicMock,
            mock_setup_logging: MagicMock,
            mock_parse_args: MagicMock,
            mock_main: MagicMock,
            ) -> None:
        """Test that init function calls setup_logging with correct script name."""
        # Setup mock arguments
        mock_parse_args.return_value = argparse.Namespace(path=".", verbose=False)

        # Call init function
        init()

        # Verify setup_logging was called with script name
        mock_setup_logging.assert_called_once_with("directory_walker")

    @patch('directory_walker.main')
    @patch('directory_walker.argparse.ArgumentParser.parse_args')
    @patch('directory_walker.setup_logging')
    @patch('directory_walker.check_platform')
    def test_init_parses_command_line_arguments(
            self,
            mock_check_platform: MagicMock,
            mock_setup_logging: MagicMock,
            mock_parse_args: MagicMock,
            mock_main: MagicMock,
            ) -> None:
        """Test that init function parses command line arguments correctly."""
        # Setup mock arguments with specific values
        test_args = argparse.Namespace(path="/test/path", verbose=True)
        mock_parse_args.return_value = test_args

        # Call init function
        init()

        # Verify parse_args was called
        mock_parse_args.assert_called_once()

        # Verify main was called with the parsed arguments
        mock_main.assert_called_once_with(args=test_args)

    @patch('directory_walker.main')
    @patch('directory_walker.argparse.ArgumentParser.parse_args')
    @patch('directory_walker.setup_logging')
    @patch('directory_walker.check_platform')
    def test_init_calls_main_with_parsed_args(
            self,
            mock_check_platform: MagicMock,
            mock_setup_logging: MagicMock,
            mock_parse_args: MagicMock,
            mock_main: MagicMock,
            ) -> None:
        """Test that init function calls main with parsed arguments."""
        # Setup mock arguments
        test_args = argparse.Namespace(path="./test", verbose=False)
        mock_parse_args.return_value = test_args

        # Call init function
        init()

        # Verify main was called once with correct arguments
        mock_main.assert_called_once_with(args=test_args)

    @patch('directory_walker.main')
    @patch('directory_walker.argparse.ArgumentParser.parse_args')
    @patch('directory_walker.setup_logging')
    @patch('directory_walker.check_platform')
    def test_init_execution_order(
            self,
            mock_check_platform: MagicMock,
            mock_setup_logging: MagicMock,
            mock_parse_args: MagicMock,
            mock_main: MagicMock,
            ) -> None:
        """Test that init function calls methods in correct order."""
        # Setup mock arguments
        mock_parse_args.return_value = argparse.Namespace(path=".", verbose=False)

        # Create a manager to track call order
        manager = MagicMock()
        manager.attach_mock(mock_check_platform, 'check_platform')
        manager.attach_mock(mock_setup_logging, 'setup_logging')
        manager.attach_mock(mock_parse_args, 'parse_args')
        manager.attach_mock(mock_main, 'main')

        # Call init function
        init()

        # Extract method call names from manager to verify order
        call_names = [call[0] for call in manager.method_calls]

        # Verify we have 4 calls
        self.assertEqual(len(call_names), 4)

        # Verify calls were made in correct order: check_platform, setup_logging, parse_args, main
        self.assertEqual(call_names[0], 'check_platform')
        self.assertEqual(call_names[1], 'setup_logging')
        self.assertEqual(call_names[2], 'parse_args')
        self.assertEqual(call_names[3], 'main')

    @patch('directory_walker.main')
    @patch('directory_walker.argparse.ArgumentParser.parse_args')
    @patch('directory_walker.setup_logging')
    @patch('directory_walker.check_platform')
    def test_init_stops_on_platform_check_failure(
            self,
            mock_check_platform: MagicMock,
            mock_setup_logging: MagicMock,
            mock_parse_args: MagicMock,
            mock_main: MagicMock,
            ) -> None:
        """Test that init function stops execution if platform check fails."""
        # Mock check_platform to raise OSError
        mock_check_platform.side_effect = OSError("Platform not supported")

        # Call init and expect it to raise OSError
        with self.assertRaises(OSError):
            init()

        # Verify check_platform was called
        mock_check_platform.assert_called_once()

        # Verify subsequent functions were not called
        mock_setup_logging.assert_not_called()
        mock_parse_args.assert_not_called()
        mock_main.assert_not_called()


class TestPlatformChecking(BaseTestCase):
    """Test cases for platform checking in main module."""

    @patch('directory_walker.platform.system')
    def test_check_platform_raises_on_non_windows(self, mock_platform: MagicMock) -> None:
        """Test that check_platform function raises OSError for non-Windows platforms."""
        # Mock platform.system to return Linux
        mock_platform.return_value = "Linux"

        # Call check_platform which should raise OSError
        with self.assertRaises(OSError) as context:
            check_platform()

        # Verify error message contains platform information
        self.assertIn("Windows platforms only", str(context.exception))
        self.assertIn("Linux", str(context.exception))

        # Verify platform.system was called
        mock_platform.assert_called()

    @patch('directory_walker.platform.system')
    def test_check_platform_passes_on_windows(self, mock_platform: MagicMock) -> None:
        """Test that check_platform function does not raise error on Windows platform."""
        # Mock platform.system to return Windows
        mock_platform.return_value = "Windows"

        # Call check_platform which should not raise any exception
        try:
            check_platform()
        except OSError:
            self.fail("check_platform() raised OSError unexpectedly on Windows platform")

        # Verify platform.system was called
        mock_platform.assert_called()

    @patch('directory_walker.platform.system')
    def test_check_platform_includes_platform_name_in_error(self, mock_platform: MagicMock) -> None:
        """Test that check_platform error message includes the actual platform name."""
        # Mock platform.system to return macOS
        mock_platform.return_value = "Darwin"

        # Call check_platform which should raise OSError with Darwin in message
        with self.assertRaises(OSError) as context:
            check_platform()

        # Verify error message contains the specific platform name
        self.assertIn("Darwin", str(context.exception))
        self.assertIn("fleet", str(context.exception))


if __name__ == "__main__":
    unittest.main()
