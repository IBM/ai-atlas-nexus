# The purpose of this makefile is to update pydantic classes and graph output

VERSION = $(shell git tag | tail -1)

MAKEFLAGS += --warn-undefined-variables

SCHEMA_NAME = ai-risk-ontology
LINKML_SCHEMA_NAME = ai-risk-ontology
SOURCE_SCHEMA_PATH = src/ai_atlas_nexus/ai_risk_ontology/schema
KG_DATA_PATH = src/ai_atlas_nexus/data/knowledge_graph
DATAMODEL_PATH = src/ai_atlas_nexus/ai_risk_ontology/datamodel

SHELL := bash
.SHELLFLAGS := -eu -o pipefail -c
.DEFAULT_GOAL := help
.DELETE_ON_ERROR:
.SUFFIXES:
.SECONDARY:

RUN=pipenv run

help: status
	@echo ""
	@echo "make test -- runs tests"
	@echo "make help -- show this help"
	@echo "make lift_mappings_from_tsv -- lift mappings from all tsv files to yaml directory."
	@echo "make expand_jurisdictions -- list the jurisdiction enum values from the DPV Location vocabulary"
	@echo "make compile_pydantic_model -- update pydantic classes"
	@echo "make regenerate_documentation -- regenerate the documentation"
	@echo "make regenerate_graph_output -- export the graph with all instances"
	@echo "make regenerate_owl_schema -- export the schema as OWL"
	@echo "make regenerate_risk_atlas_as_tex -- export the IBM AI risk atlas as .tex"
	@echo "make regenerate_cypher_code -- export the graph with all instances to Cypher queries"
	@echo "make regenerate_graph_as_sigma_js_json -- export the graph with all instances to a Sigma js JSON"
	@echo "make lint_schema -- schema linter shortcut"
	@echo ""

status:
	@echo "Project: $(SCHEMA_NAME)"
	@echo "Datafolder: $(SOURCE_SCHEMA_PATH)"

regenerate_documentation:
	gen-doc -d docs/ontology $(SOURCE_SCHEMA_PATH)/${LINKML_SCHEMA_NAME}.yaml
	mkdir -p docs/schema
	cp $(SOURCE_SCHEMA_PATH)/*.yaml docs/schema/

lift_mappings_from_tsv:
	python ./src/ai_atlas_nexus/ai_risk_ontology/util/lifting/import_entity_mappings.py

expand_jurisdictions:
	python ./src/ai_atlas_nexus/ai_risk_ontology/util/expand_jurisdictions.py

compile_pydantic_model:
	gen-pydantic --meta auto $(SOURCE_SCHEMA_PATH)/${LINKML_SCHEMA_NAME}.yaml > ${DATAMODEL_PATH}/ai_risk_ontology.py

regenerate_graph_output:
	python ./src/ai_atlas_nexus/ai_risk_ontology/util/export_graph.py

regenerate_owl_schema:
	gen-owl $(SOURCE_SCHEMA_PATH)/${LINKML_SCHEMA_NAME}.yaml --metadata-profile 'linkml' \
	--no-use-native-uris \
	--default-permissible-value-type 'http://www.w3.org/2004/02/skos/core#Concept' \
	--skip-vacuous-min-zero-cardinality-axioms \
	> graph_export/owl/${LINKML_SCHEMA_NAME}_schema.ttl

regenerate_risk_atlas_as_tex:
	python ./src/ai_atlas_nexus/ai_risk_ontology/util/export_risk_atlas_tex.py

regenerate_cypher_code:
	python ./src/ai_atlas_nexus/ai_risk_ontology/util/export_cypher.py

regenerate_graph_as_sigma_js_json:
	python ./src/ai_atlas_nexus/ai_risk_ontology/util/export_json_graph.py

lint_schema:
	linkml-lint $(SOURCE_SCHEMA_PATH)/${LINKML_SCHEMA_NAME}.yaml

test:
	pytest
