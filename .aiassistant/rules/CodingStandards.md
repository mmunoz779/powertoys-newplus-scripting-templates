---
apply: always
---

Never add security vulnerabilities in the code you write, verify by checking against known CVEs. Provide test cases for changes you make in a test file. Provide suggestions in the chat for commands to run as well as when to split up a file. At the end of every message provide a short git commit message describing the changes in general, and add a detailed changelog in the extra commit details.

Follow the coding standards listed below:
- All variables names must be at least three characters, the only exception is fp for a file pointer
- All code blocks will have a comment above them explaining what it is doing
- Any outdated comments or code are removed
- Avoid unnecessary variables
- Follow object-oriented design principles
- Always provide docstrings for functions
- Maintain the existing format in the codebase, do not change any existing styling
- Avoid ternaries unless required
- Any atypical code has a comment justifying why it is deviating from coding standards and community best practice
- Add log statements for any edge case
- Always handle errors or add a comment if re-raising to be handled at a higher level
- Always use explicit typing including typehints
- Group related imports, then sort alphabetically within and across groups
- Avoid platform-specific code without adding a handling case that raises a detailed exception if on the wrong platform as soon as the script is run
- Test cases must always test functionality in the main script and use assert statements to verify the side effects and return values