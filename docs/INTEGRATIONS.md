# ARBR Integration Guide for BI Platforms

> **ARBR enables Business Intelligence providers (Tableau, Power BI, etc.) to deliver actionable insights directly to autonomous agents.**
> 
> By augmenting traditional human-readable reports with ARBR containers, analytical engines can bridge the gap between anomaly detection and autonomous resolution.

## Why Integrate ARBR?

Integration with ARBR allows BI and reporting platforms to:
1.  **Enhance Actionability**: Provide specific, machine-readable recommendations that can be consumed by AI agents.
2.  **Verify Provenance**: Use cryptographic signing to provide a verifiable audit trail for every insight.
3.  **Standardize Exports**: Deliver a consistent file format that is compatible with various Agent SDKs and frameworks.

---

## 📊 Tableau Integration

### 1. Dashboard Extension
Tableau Extensions can be used to add ARBR export functionality directly to a dashboard.
*   **Workflow**: A "Prepare for Agent" action on the dashboard.
*   **Technical Approach**:
    *   Utilize the `tableau.extensions` API to extract data from relevant worksheets.
    *   Map data findings to ARBR `Insight` and `Recommendation` objects.
    *   Utilize the `arbr` library in a backend service to package and sign the report.

### 2. Analytical Extensions
Integrate ARBR logic into Tableau's computation layer.
*   Use **TabPy** to call Python functions that generate ARBR metadata based on real-time dashboard filter states.

---

## 📈 Power BI Integration

### 1. Automated Workflows (Power Automate)
Trigger ARBR generation based on data alerts.
*   **Trigger**: A scorecard or KPI hits a predefined threshold.
*   **Action**: An automated flow calls a service running the `arbr` library to generate a signed recommendation for downstream agent consumption.

### 2. Data Transformation (Power Query)
Include ARBR metadata as part of the data ingestion and transformation process, ensuring insights are "Agent-Ready" from the source.

---

## 🔍 General Implementation Pattern

Professional integrations should focus on the following pillars:

1.  **Conclusion over Raw Data**: ARBR is designed for *insights* and *recommendations*, not bulk data transfer. Focus on exporting the "so what?" of the data.
2.  **Cryptographic Integrity**: Always sign exports using a private key managed by your platform's secure credential store.
3.  **Clear Constraints**: Provide agents with well-defined guardrails (e.g., `min_price`, `max_discount`) to ensure safe autonomous execution.

---

### Legal Disclaimer

**Trademarks**: *Tableau, Power BI, Looker, and other product names are trademarks of their respective owners. Mention of these products is for technical illustration purposes and does not imply sponsorship, affiliation, or endorsement by the trademark owners.*

**Usage**: *Integration patterns described here are for guidance. Developers are responsible for ensuring their integrations comply with the terms of service of their respective BI platforms.*

---

*Interested in building an official connector? See [CONTRIBUTING.md](../CONTRIBUTING.md) to join the ARBR ecosystem.*
