.PHONY: install test lint type demo

install:
	pip install -e ".[dev]"

test:
	pytest

lint:
	ruff check .

type:
	mypy

demo:
	python examples/demo.py
