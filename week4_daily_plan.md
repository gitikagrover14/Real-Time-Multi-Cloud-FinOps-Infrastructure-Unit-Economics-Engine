# Taeyun — Week 4 Daily Plan

**Project:** Real-Time Multi-Cloud FinOps & Infrastructure Unit Economics Engine  
**Assignment:** Role-Based Access Control (RBAC), Row-Level Security (RLS), and Financial Optimization Analysis  
**Coordination:** Gitika owns Power BI dashboard and predictive-analytics integration; Taeyun owns security groundwork and optimization reporting.

| Day | Main activity | Deliverable / coordination |
|---|---|---|
| 1 | Review MySQL/dbt warehouse, tenants, team tags, and security gaps. Specify preliminary role model and cost-center boundaries. | Security requirements, profile, proposed scope mapping, risk register, handoff for Gitika's dashboard data model. |
| 2 | Confirm cost-center owners; create approved department/cost-center mapping and fact-to-center allocation plan, including unattributed charges. | Validated mapping tables and secure reporting-model specifications. Do **not** make up departments or approvers. |
| 3 | Configure RBAC/RLS in Power BI using approved identity grants and cost-center keys; block all unmapped records. | Dynamic RLS expressions and role deployment evidence; test with actual Viewer identities. |
| 4 | Test permitted and forbidden access across tenants/teams and drill-through, service, resource, and export paths; integrate with Gitika. | Security test logs, corrections, and dashboard integration handoff. |
| 5 | Consolidate historical service/resource unit economics and potential waste observations. | Unit economics and potential-waste report; explicitly identify unallocated, non-resource charges. |
| 6 | Evaluate Week 3 reserved/on-demand and dynamic-scaling strategies against consistent baselines and operating constraints; describe margin implications using transparent assumptions. | Financial optimization report, savings sensitivity and assumptions; avoid inventing revenue or achieved savings. |
| 7 | Final RLS and financial QA; prepare final report and presentation and coordinate dashboard acceptance. | Comprehensive results, known limits, evidence package, GitHub-ready documentation and final project review. |

**Prerequisites / gates:** Department ownership, actual user UPNs, privileges, and approval workflow are not present in the synthetic source; production RLS remains blocked until signed off. Overall forecasts and pre-aggregated unit-economics tables are not automatically secured by a tenant-level RLS policy.
