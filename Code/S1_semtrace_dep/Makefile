# Tiện ích gọi lệnh. Windows không có make: chạy trực tiếp các lệnh `python run.py ...` trong README.
PY ?= python3
test:
	$(PY) -m unittest discover -s tests -t .
selfcheck:
	$(PY) run.py selfcheck
smoke:
	$(PY) run.py gen-all --group smoke --split dev
	$(PY) run.py run --run configs/run_smoke_mock.json
	$(PY) run.py analyze --run configs/run_smoke_mock.json --hyp prereg/hypotheses_smoke.json --allow-mock
