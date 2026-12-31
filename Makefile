.PHONY: install run demo test screenshots icons package clean

install:
	python -m pip install -e .

run:
	PYTHONPATH=src python -m bluedesk

demo:
	PYTHONPATH=src python -m bluedesk --demo

test:
	QT_QPA_PLATFORM=offscreen PYTHONPATH=src python -m pytest -q

screenshots:
	QT_QPA_PLATFORM=offscreen PYTHONPATH=src python scripts/capture_demo.py --overview-only --language en --appearance light
	QT_QPA_PLATFORM=offscreen PYTHONPATH=src python scripts/capture_demo.py --overview-only --language zh --appearance dark

icons:
	PYTHONPATH=src python scripts/export_icons.py

package:
	python scripts/package.py

clean:
	rm -rf build dist .pytest_cache src/*.egg-info
