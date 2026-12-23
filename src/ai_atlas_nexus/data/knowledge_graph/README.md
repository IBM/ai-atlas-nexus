## A knowledge graph represented as LinkML instance data

This folder contains YAML files with data about concrete instances of the AI risk ontology.
Some of these files have been generated using some tooling as described in the [src\ai_atlas_nexus\ai_risk_ontology\util](../../ai_risk_ontology/util/README.md) folder.

For more information about LinkML data instances see [the LinkML documentation](https://linkml.io/linkml/intro/tutorial01.html#creating-and-validating-data).

- `ai_commons_data.yaml`: Some basic common definitions like licenses, modalities or AI tasks that are used by AI models and AI risks alike

### Resources

| File name                                   | Type                   | Description                                                                                           |
| ------------------------------------------- | ---------------------- | ----------------------------------------------------------------------------------------------------- |
| `risk_atlas_data.yaml`                      | RiskTaxonomy           | The IBM risk atlas taxonomy                                                                           |
| `granite_guardian_dimensions.yaml`          | RiskTaxonomy           | Risk dimensions as covered by the IBM Granite Guardian models                                         |
| `nist_ai_rmf_data.yaml`                     | RiskTaxonomy           | The NIST AI Risk Management Framework risk taxonomy                                                   |
| `nist_ai_rmf_actions_data.yaml`             | Actions                | The NIST AI Risk Management Framework risk related actions                                            |
| `owasp_llm_2.0_data.yaml`                   | RiskTaxonomy           | The OWASP Top 10 for Large Language Model Applications version 2 risk definitions.                    |
| `owasp_asi_data.yaml`                       | RiskTaxonomy           | The OWASP Top 10 for Agentic Applications 2026 risk definitions                                       |
| `owasp_ast10_data.yaml`                     | RiskTaxonomy           | The OWASP Agentic Skills Top 10 v1.0 (2026 Edition) risk definitions                                  |
| `owasp_ast10_actions_data.yaml`             | Actions                | Preventive mitigations from the OWASP Agentic Skills Top 10 whitepaper                                |
| `owasp_ast10_incidents_data.yaml`           | RiskIncidents          | Real-world evidence reported in the OWASP Agentic Skills Top 10 whitepaper                            |
| `owasp_ast10_references_data.yaml`          | Documents              | External references, and the AISVS/ASVS/CWE/ISO 42001 targets the AST10 mappings point at             |
| `owasp_mcp_top10_data.yaml`                 | RiskTaxonomy           | The OWASP Top 10 for Model Context Protocol risk definitions                                          |
| `csa_maestro_data.yaml`                     | RiskTaxonomy           | The CSA MAESTRO seven-layer reference architecture, used to categorise risks by layer                 |
| `mit_ai_risk_repository_data.yaml`          | RiskTaxonomy           | The MIT AI Risk Repository risk taxonomy                                                              |
| `ailuminate.yaml`                           | RiskTaxonomy           | The AILuminate benchmark risk taxonomy                                                                |
| `credo.yaml`                                | RiskTaxonomy           | the Unified Control Framework from Credo                                                              |
| `shieldgemma_dimensions.yaml`               | RiskTaxonomy           | ShieldGemma Safety Categories for content moderation                                                  |
| `shieldgemma_models.yaml`                   | AiModels               | ShieldGemma AI Models                                                                                 |
| `ibm_capabilities_data.yaml`                | AICapabilitiesTaxonomy | The IBM risk atlas taxonomy                                                                           |
| `principles_australia.yaml`                 | Principles             | Australia's AI Ethics Principles                                                                      |
| `principles_un.yaml`                        | Principles             | Principles for the ethical use of artificial intelligence in the United Nations system                |
| `principles_oecd.yaml`                      | Principles             | OECD AI Principles                                                                                    |
| `principles_ibm_trust.yaml`                 | Principles             | IBM's Principles for Trust and Transparency                                                           |
| `principles_rbi_free_ai.yaml`               | Principles             | The 7 Sutras of the Reserve Bank of India FREE-AI Committee Report                                    |
| `principles_meity_ai_governance.yaml`       | Principles             | The 7 Sutras of the MeitY India AI Governance Guidelines                                              |
| `mit_ai_risk_mitigation_data.yaml`          | RiskControlTaxonomy    | MIT AI Risk Mitigation Taxonomy                                                                       |
| `mit_ai_risk_repository_data_controls.yaml` | RiskControls           | Controls categorised by MIT AI Risk Mitigation Taxonomy                                               |
| `mitre_atlas_mitigations_data.yaml`         | Actions                | The 44 mitigations of MITRE ATLAS v2026.11                                                            |
| `mitre_d3fend_data.yaml`                    | Actions                | MITRE D3FEND 1.7.0 defensive techniques that the mappings refer to                                    |
| `datasets.yaml`                             | Datasets               | A collection of datasets that are used for AI model training                                          |
| `ai_eval_data.yaml`                         | AIEvals                | A collection of AI model evaluation methods, e.g. to evaluate the toxicity of an AI model             |
| `ibm_granite_3_instruct_data.yaml`          | AIModels               | A collection of IBM Granite 3.0 instruct models including results of some model evaluations performed |
