.PHONY: help install run build-apk build-aab

help:
	@echo "Available targets:"
	@echo "  install    Install project dependencies"
	@echo "  run        Run the app with Flet"
	@echo "  build-apk  Build an APK for direct installation or sideloading"
	@echo "  build-aab  Build an Android App Bundle for Google Play distribution"

install:
	uv sync

run:
	uv run flet run main.py

build-apk:
	uv run flet build apk

build-aab:
	uv run flet build aab
