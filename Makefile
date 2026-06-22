.PHONY: run test clean install data

install:
	pip install -r requirements.txt

data:
	python data/generate_data.py

run:
	python main.py

test:
	python -m pytest tests/ -v --tb=short

clean:
	rm -f data/raw/*.csv data/outputs/*.csv data/outputs/*.xlsx
	rm -f dashboard/screenshots/*.png dashboard/data.json
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true

all: install data run test
