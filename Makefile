ifeq ($(OS),Windows_NT)
PYTHON ?= python
VENV_PYTHON = backend/.venv/Scripts/python.exe
VENV_PYTHON_BACKEND = .venv/Scripts/python.exe
ELECTRON_PLATFORM = win
CLEAN_BACKEND_DIST = $(PYTHON) -c "import shutil; shutil.rmtree('backend/dist', ignore_errors=True)"
CLEAN_GENERATED = $(PYTHON) -c "import shutil; [shutil.rmtree(path, ignore_errors=True) for path in ('dist', 'backend/dist', 'backend/build', 'frontend/dist', 'frontend/dist_electron')]"
else
PYTHON ?= python3
VENV_PYTHON = backend/.venv/bin/python
VENV_PYTHON_BACKEND = .venv/bin/python
CLEAN_BACKEND_DIST = $(PYTHON) -c "import shutil; shutil.rmtree('backend/dist', ignore_errors=True)"
CLEAN_GENERATED = $(PYTHON) -c "import shutil; [shutil.rmtree(path, ignore_errors=True) for path in ('dist', 'backend/dist', 'backend/build', 'frontend/dist', 'frontend/dist_electron')]"
ifeq ($(shell uname -s),Darwin)
ELECTRON_PLATFORM = mac
else
ELECTRON_PLATFORM = linux
endif
endif

.PHONY: help install-linux-venv setup test build-pypi publish-pypi build-zip build-backend build-desktop clean

help:
	@echo "setup          Create the Python environment and install dependencies"
	@echo "install-linux-venv  Install python3-venv on Debian/Ubuntu Linux"
	@echo "test           Run the backend test suite"
	@echo "build-pypi     Build and validate the knodes PyPI distributions"
	@echo "publish-pypi   Build and upload knodes to PyPI"
	@echo "build-zip      Create dist/knodes-package.zip"
	@echo "build-backend Build the FastAPI executable with PyInstaller"
	@echo "build-desktop  Build the backend and native Electron installer"
	@echo "clean          Remove generated build artifacts"

install-linux-venv:
ifeq ($(shell uname -s),Linux)
	@if command -v apt-get >/dev/null 2>&1; then \
		sudo apt-get update && sudo apt-get install -y python3-venv; \
	else \
		echo "This target requires apt-get; install Python venv support with your Linux package manager."; \
		exit 1; \
	fi
else
	@echo "install-linux-venv is only for Debian/Ubuntu Linux."; exit 1
endif

setup:
	$(PYTHON) -m venv backend/.venv
	"$(VENV_PYTHON)" -m pip install --upgrade pip
	"$(VENV_PYTHON)" -m pip install -e backend
	"$(VENV_PYTHON)" -m pip install "setuptools<81" -r backend/requirements.txt pytest pyinstaller build twine
	cd frontend && npm install

test:
	"$(VENV_PYTHON)" -m pytest backend/test_knodes.py

build-pypi:
	$(CLEAN_BACKEND_DIST)
	cd backend && "$(VENV_PYTHON_BACKEND)" -m build
	cd backend && "$(VENV_PYTHON_BACKEND)" -m twine check dist/*

publish-pypi: build-pypi
	cd backend && "$(VENV_PYTHON_BACKEND)" -m twine upload dist/*

build-zip:
	"$(VENV_PYTHON)" -c "from pathlib import Path; import zipfile; source=Path('backend/knodes'); target=Path('dist/knodes-package.zip'); target.parent.mkdir(parents=True, exist_ok=True); archive=zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED); [archive.write(path, path.relative_to(source.parent)) for path in source.rglob('*.py') if '__pycache__' not in path.parts and path.suffix != '.pyc']; archive.write(Path('backend/knodes-requirements.txt'), 'requirements.txt'); archive.close()"

build-backend:
	cd backend && "$(VENV_PYTHON_BACKEND)" -m PyInstaller --clean backend-api.spec

build-desktop: build-backend
	cd frontend && npm run build && npx electron-builder --$(ELECTRON_PLATFORM) --publish never

clean:
	$(CLEAN_GENERATED)
