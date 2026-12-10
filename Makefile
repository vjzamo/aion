# AION INTEROP — Build y release reproducible
#
# Uso:
#   make wheel          # Construir wheel (reproducible: SOURCE_DATE_EPOCH = commit)
#   make checksums      # Generar checksums SHA256
#   make verify         # Verificar build (tests + wheel)
#   make clean          # Limpiar artefactos de build
#   make release        # Build completo + checksums + verificación

.PHONY: all wheel checksums verify clean release test test-rust test-python

PYTHON := python3
VENV := .venv-build
WHEEL_DIR := dist
CHECKSUM_FILE := dist/SHA256SUMS

# Reproducible: las marcas de tiempo del zip se fijan a la fecha del último
# commit (SOURCE_DATE_EPOCH, el estándar de builds reproducibles). Sin ello,
# dos builds del mismo código dan sha256 distintos (medido, revisión XLIII).
SOURCE_DATE_EPOCH ?= $(shell git log -1 --format=%ct 2>/dev/null || date +%s)
export SOURCE_DATE_EPOCH

# Versión actual (sincronizar con pyproject.toml)
VERSION := 0.1.0
WHEEL_NAME := aion_interop-$(VERSION)-py3-none-any.whl

all: verify

# Crear entorno de build aislado
$(VENV)/bin/activate:
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip build

# Construir wheel
wheel: $(VENV)/bin/activate
	@echo "🔨 Construyendo wheel..."
	@mkdir -p $(WHEEL_DIR)
	$(VENV)/bin/python -m build --wheel --outdir $(WHEEL_DIR)
	@echo "✅ Wheel construida: $(WHEEL_DIR)/$(WHEEL_NAME)"

# Generar checksums SHA256
checksums: wheel
	@echo "🔐 Generando checksums..."
	@mkdir -p $(WHEEL_DIR)
	@cd $(WHEEL_DIR) && sha256sum $(WHEEL_NAME) > SHA256SUMS
	@echo "✅ Checksums generados: $(CHECKSUM_FILE)"
	@cat $(CHECKSUM_FILE)

# Verificar checksums
verify-checksums:
	@echo "🔍 Verificando checksums..."
	@cd $(WHEEL_DIR) && sha256sum -c SHA256SUMS
	@echo "✅ Checksums verificados"

# Tests Python
test-python:
	@echo "🧪 Ejecutando tests Python..."
	$(PYTHON) -m pytest aionzero/test_*.py -q --tb=short
	@echo "✅ Tests Python passados"

# Tests Rust
test-rust:
	@echo "🧪 Ejecutando tests Rust..."
	cd aionzero-rs && cargo test --quiet
	@echo "✅ Tests Rust passados"

# Todos los tests
test: test-python test-rust
	@echo "🧪 Comprobando las promesas públicas contra los artefactos reales..."
	$(PYTHON) tools/check_claims.py
	@echo "✅ Promesas comprobadas (un SKIP no cuenta como PASS)"

# Verificar build completo
verify: test wheel checksums verify-checksums
	@echo ""
	@echo "✅ Build completo verificado:"
	@echo "   - Tests: todos passing"
	@echo "   - Wheel: $(WHEEL_DIR)/$(WHEEL_NAME)"
	@echo "   - Checksums: $(CHECKSUM_FILE)"
	@echo ""
	@echo "Para publicar:"
	@echo "   1. Verificar checksums manualmente"
	@echo "   2. Subir a GitHub releases"
	@echo "   3. (Opcional) Publicar a PyPI con: twine upload $(WHEEL_DIR)/*"

# Release completo (build + verify)
release: verify
	@echo ""
	@echo "🚀 Release $(VERSION) listo para publicar"
	@echo ""
	@echo "Archivos a publicar:"
	@ls -lh $(WHEEL_DIR)/$(WHEEL_NAME) $(CHECKSUM_FILE)

# Limpiar artefactos de build
clean:
	@echo "🧹 Limpiando artefactos..."
	rm -rf $(WHEEL_DIR) build $(VENV) *.egg-info .pytest_cache
	rm -rf aionzero-rs/target
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "✅ Limpieza completada"

# Información del build
info:
	@echo "AION INTEROP Build Info"
	@echo "======================="
	@echo "Python: $(shell $(PYTHON) --version)"
	@echo "Rust: $(shell rustc --version 2>/dev/null || echo 'not installed')"
	@echo "Version: $(VERSION)"
	@echo "Wheel: $(WHEEL_DIR)/$(WHEEL_NAME)"