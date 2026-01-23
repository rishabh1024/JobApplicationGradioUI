---
title: EasyApply
emoji: 🏢
colorFrom: red
colorTo: indigo
sdk: gradio
sdk_version: 6.4.0
base_path: /job_writer_ui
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

## 📁 Architecture Overview

The codebase follows a clean, modular architecture with clear separation of concerns:

```
job_writer_ui/
├── app.py                  # Application entry point (UI layout)
├── config.py              # Backward compatibility layer
├── constants.py           # Static configuration values
├── settings.py            # Environment variable management
├── logging_config.py      # Centralized logging configuration
├── requirements.txt       # Python dependencies
│
├── api/
│   └── workflow.py        # LangGraph workflow orchestration
│
├── ui/
│   ├── callbacks.py       # Gradio event handlers
│   └── handlers.py        # Workflow event handlers
│
├── utils/
│   ├── content.py         # Content extraction & download
│   ├── formatters.py      # Chat formatting utilities
│   ├── state.py           # Session state management
│   └── validation.py      # Form validation logic
│
└── static/
    ├── custom.css         # Custom styling
    └── js.py              # Client-side JavaScript
```

### Key Design Principles

1. **Configuration Layer** (`constants.py`, `settings.py`, `logging_config.py`)
   - All static values centralized in `constants.py`
   - Environment loading handled by `settings.py`
   - Logging configuration via `dictConfig` pattern

2. **Workflow Service Layer** (`api/workflow.py`)
   - `WorkflowManager` class encapsulates all LangGraph interactions
   - Returns plain data structures (no Gradio objects)
   - Fully testable in isolation

3. **UI Layer** (`app.py`, `ui/callbacks.py`, `ui/handlers.py`)
   - Declarative UI layout in `app.py`
   - Thin callbacks in `ui/callbacks.py`
   - Workflow event handlers in `ui/handlers.py`
   - No business logic in UI components

4. **Utilities** (`utils/`)
   - Reusable helpers for validation, formatting, and content handling
   - Pure functions with minimal dependencies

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

## 🐛 Troubleshooting

### Common Issues

**Import Errors**
```bash
# Ensure you're in the job_writer_ui directory
cd job_writer_ui
python -c "import app"
```

**LangGraph Connection Errors**
- Check `.env` file has correct `LANGGRAPH_API_URL`
- Verify API endpoint is accessible
- Check logs in `logs/` directory

**Port Already in Use**
- Change `APP_PORT` in `.env` file
- Or kill the process using the port

### Logs

Application logs are stored in `logs/app.log` with the following format:
```
2026-01-21 10:30:45,123 - module_name - INFO - Log message
```

## 📦 Dependencies

### Core Dependencies
- `gradio>=4.0.0` - UI framework
- `langgraph-sdk>=0.0.34` - Workflow orchestration
- `python-dotenv>=1.0.0` - Environment management
- `pydantic>=2.0.0` - Data validation
- `requests>=2.31.0` - HTTP client

### Development Dependencies
- `black>=26.0.0` - Code formatter
- `isort>=7.0.0` - Import sorter
- `flake8>=7.0.0` - Linter
- `pytest>=8.0.0` - Testing framework
- `mypy>=1.13.0` - Type checker

## 📄 License

[Add license information here]

## 🤝 Support

For issues, questions, or contributions, please [open an issue](link-to-issues) on GitHub.

---

**Built with** ❤️ **using Gradio and LangGraph**
