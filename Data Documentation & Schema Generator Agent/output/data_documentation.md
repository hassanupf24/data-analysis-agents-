# Data Documentation: Test User Data
**Generated At:** 2026-02-04T02:13:27.147281

## 1. Executive Summary
Dataset contains 100 rows and 9 columns. Potential primary keys identified: user_id, signup_date, legacy_id. WARNING: 3 columns require attention due to ambiguity (mixed_col, constant_col, empty_col).

| Metric | Value |
|---|---|
| Row Count | 100 |
| Column Count | 9 |
| Memory Usage | 30.57 KB |

## 2. Data Quality Risks & Ambiguities
> ⚠️ **Attention Required**: The following columns have structural issues or mixed types.

- **mixed_col**: Mixed types detected: ['int', 'str']
- **constant_col**: Constant value
- **empty_col**: All values are null

## 3. Identifiers
The following columns are 100% unique and non-null, making them strong candidates for Primary Keys:
- `user_id`
- `signup_date`
- `legacy_id`

## 4. Data Dictionary
| Column | Inferred Type | Missing (%) | Unique | Description / Notes |
|---|---|---|---|---|
| **user_id** | `ID (Integer)` | 0.0% | 100 (Unique) | - |
| **score** | `Numerical` | 6.0% | 94 | Range: [1.381882271559995 - 75.92629141977729] |
| **status** | `Categorical` | 1.0% | 3 | Examples: Pending, Active, Inactive... |
| **signup_date** | `Datetime` | 0.0% | 100 (Unique) | Range: [2023-01-01 00:00:00 - 2023-04-10 00:00:00] |
| **legacy_id** | `ID (String)` | 0.0% | 100 (Unique) | - |
| **mixed_col** | `Mixed` | 0.0% | 4 | Examples: 1, two, 3...<br>⚠️ Mixed types detected: ['int', 'str'] |
| **constant_col** | `Categorical` | 0.0% | 1 | Examples: fixed...<br>⚠️ Constant value |
| **empty_col** | `Empty` | 100.0% | 0 | ⚠️ All values are null |
| **date_string** | `Datetime (String parsed)` | 0.0% | 2 | ❓ Inferred datetime from strings; verify format consistency. |

## 5. Categorical Value Distributions
### status
| Value | Count |
|---|---|
| Pending | 36 |
| Active | 35 |
| Inactive | 28 |

### constant_col
| Value | Count |
|---|---|
| fixed | 100 |
