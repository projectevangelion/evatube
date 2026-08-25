# Contributing to EvaTube

Thank you for your interest in contributing to EvaTube! We appreciate bug reports, feature requests, documentation improvements, and code contributions.

---

## Code of Conduct

All contributors and maintainers are expected to adhere to our [Code of Conduct](CODE_OF_CONDUCT.md). Please read it before participating in discussions or submitting pull requests.

---

## How to Contribute

### 1. Reporting Bugs

- Search the existing [GitHub Issues](https://github.com/projectevangelion/evatube/issues) to ensure the issue has not already been reported.
- If not found, open a new issue using our **Bug Report** template.
- Include detailed information:
  - Operating system and Python version
  - Exact command or code executed
  - URL causing the issue (if public and permissible)
  - Full terminal output or traceback
  - Expected vs. actual behavior

### 2. Suggesting Enhancements or New Extractors

- Check existing issues and discussions to avoid duplicate suggestions.
- Submit a **Feature Request** issue detailing:
  - The feature or platform extractor you would like added
  - Example URLs or use cases
  - Any relevant technical details (API endpoints, manifest types)

### 3. Submitting Code Changes

1. **Fork and Clone** the repository:
   ```bash
   git clone https://github.com/<your-username>/evatube.git
   cd evatube
   ```

2. **Create a Virtual Environment**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\\Scripts\\activate
   ```

3. **Install in Editable Mode with Dev Dependencies**:
   ```bash
   pip install -e ".[dev]"
   ```

4. **Create a Topic Branch**:
   ```bash
   git checkout -b feature/my-new-feature
   ```

5. **Make Your Changes**:
   - Write clear, concise, and documented Python code.
   - Maintain zero external runtime dependencies for core extraction and downloading logic.
   - Follow PEP 8 guidelines.
   - Add unit tests under `tests/` for new functionality.

6. **Run Tests and Linters**:
   ```bash
   python3 -m unittest discover -s tests -v
   ruff check src tests
   ```

7. **Commit and Push**:
   - Write clear commit messages following Conventional Commits (e.g., `feat: add Vimeo extractor`, `fix: handle missing audio stream in YouTube shorts`).
   - Push your branch to your fork and submit a Pull Request against `main`.

---

## Adding a New Extractor

To add support for a new website or platform:

1. Create a new file under `src/evatube/extractors/<platform_name>.py`.
2. Subclass `BaseExtractor` from `src/evatube/extractors/base.py`.
3. Define:
   - `_VALID_URL`: Regular expression pattern matching valid URLs for this platform.
   - `IE_NAME`: Short string identifier (e.g., `"vimeo"`).
   - `IE_DESC`: Human-readable description.
   - `_real_extract(self, url: str) -> MediaInfo`: The extraction implementation returning a `MediaInfo` dataclass instance populated with `MediaFormat` instances.
4. Register the new extractor in `src/evatube/extractors/registry.py` inside `EXTRACTOR_CLASSES` (placed before `GenericIE`).
5. Add unit tests in `tests/test_extractors.py` verifying that URLs match your extractor class.

---

## Coding Standards

- **Python Version**: Support Python 3.10 and newer.
- **Type Annotations**: Use type hints (`typing` module or modern built-in types).
- **Error Handling**: Raise domain-specific exceptions from `evatube.utils.errors` (`ExtractorError`, `DownloadError`, `PostProcessorError`).
- **Formatting**: Adhere to Ruff default linting rules.

---

## License

By contributing to EvaTube, you agree that your contributions will be licensed under the project MIT License.
