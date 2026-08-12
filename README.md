---
title: EasyApply
emoji: 🏢
colorFrom: red
colorTo: indigo
sdk: gradio
sdk_version: 6.4.0
app_file: job_writer_ui/app.py
pinned: false
short_description: An intelligent application writing assistant.
---

Check out the configuration reference at https://huggingface.co/docs/hub/spaces-config-reference

# Job Application Writer UI

A Gradio-based frontend for generating personalized job application materials using LangGraph workflows.

## 🚀 Quick Start

### Prerequisites

- Python 3.12.8+
- `uv` package manager (recommended) or `pip`
- LangGraph API endpoint access

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Gradio-JobWriter-Frontend
   ```

2. **Set up virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   cd job_writer_ui
   uv pip install -r requirements.txt
   ```

4. **Configure environment**
   
   Create a `.env` file in the `job_writer_ui/` directory:
   ```env
   LANGGRAPH_API_URL=https://your-langgraph-endpoint.com
   APP_PORT=7860
   RESUME_PATH=path/to/default/resume.pdf
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

   The application will be available at `http://localhost:7860`

## 🔧 Development

### Code Quality Tools

The project uses the following tools to maintain code quality:

- **black** - Code formatting
- **isort** - Import sorting
- **flake8** - Linting
- **mypy** - Type checking
- **pytest** - Testing

### Running Linters

```bash
# Format code
black . --exclude='(venv|\.venv|__pycache__|shared_uploads)'
isort . --skip venv --skip .venv --skip __pycache__

# Check code quality
flake8 . --exclude=__pycache__,venv,.venv,shared_uploads,static \
         --max-line-length=88 --extend-ignore=E203,W503

# Type checking (when type stubs are complete)
mypy . --exclude='(venv|\.venv|__pycache__)'
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=job_writer_ui --cov-report=html
```

### Installing Development Dependencies

Always use `uv pip` for package installation:

```bash
uv pip install flake8 pytest mypy
```

## 🎨 UI Features

### Phase 1: Job Application Form
- Job posting URL input
- Email address input
- Resume file URL (optional, uses default if empty)
- Content type selection (cover letter, bullets, LinkedIn note)
- Real-time form validation

### Phase 2: Interactive Chat
- AI-powered content generation
- Feedback loop for refinement
- Cancel button (visible only during active runs)
- Progress tracking
- Session management

### Content Actions
- Copy to clipboard
- Download as file
- Start new session

## 🧪 Testing

### Manual Testing Checklist

- [ ] Generation flow works end-to-end
- [ ] Feedback submission and workflow resumption work
- [ ] Cancel button appears during run and disappears after cancellation
- [ ] Copy and download functions work correctly
- [ ] New session resets UI state properly
- [ ] Form validation catches invalid inputs
- [ ] Error handling displays appropriate messages

### Unit Testing (Planned)

Focus areas for unit tests:
- `api/workflow.py` - WorkflowManager methods
- `utils/validation.py` - Form validation logic
- `utils/formatters.py` - Chat formatting functions

Target: ≥80% coverage for `api/workflow.py`

## 📝 Contributing

### Coding Standards

1. **PEP-8 Compliance** - Follow Python style guidelines
2. **Type Hints** - Add type annotations to all functions
3. **Docstrings** - Document all public functions and classes
4. **Modularity** - No file should exceed 300 lines
5. **Single Responsibility** - Each module has one clear purpose

### Contribution Workflow

1. Create a feature branch from `main`
2. Make your changes following the coding standards
3. Run linters and fix all issues
4. Add tests for new functionality
5. Submit a pull request with clear description

### File Size Limits

To maintain code modularity:
- `app.py` - ≤300 lines (UI layout only)
- `api/workflow.py` - ≤400 lines (service layer)
- Other modules - ≤250 lines

## 📄 License

[Add license information here]

## 🤝 Support

For issues, questions, or contributions, please [open an issue](link-to-issues) on GitHub.

---

**Built with** ❤️ **using Gradio and LangGraph**
