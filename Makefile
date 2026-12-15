.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara822 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara822 demo

grafico:
	./bin/ara822 grafico assets/grafico.svg

serve:
	./bin/ara822 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara822 grafico /tmp/ara822-grafico-check.svg
	diff assets/grafico.svg /tmp/ara822-grafico-check.svg
	./bin/ara822 demo > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
