---
title: Output files
description: Every file InvenTag writes - Excel and Word reports, tag compliance JSON, snapshots and changelogs - with their names, locations and contents.
sidebar_position: 4
---

# Output files

**Who this is for:** you process InvenTag's output in scripts, or explain the
reports to others.

**What you will know after reading:** the name, location and content of every
file InvenTag writes.

Everything goes into the output folder: `bom_output/` unless you set
`--output-directory` or `output_directory` in a config template. The only
other places InvenTag writes are the files you name (`--log-file`,
`--audit-output`, `templates init --output`), your S3 bucket with `--s3-bucket`,
and with the Google options your Google Drive and, for `--google-oauth-client`,
a sign-in token file at `~/.config/inventag/google-token.json`.

Output files are created readable and writable by your user only, and new
output folders are private to your user too.

Not verified against Windows: files and folders private to your user.

The samples on this page come from offline runs against mocked AWS (sample
data).

## File list

| File | When | Content |
|---|---|---|
| `multi_account_bom_<timestamp>.xlsx` | `--create-excel`, or no output flag | The Excel report |
| `multi_account_bom_<timestamp>.docx` | `--create-word` | The Word report |
| `multi_account_bom_<timestamp>.html` | `--create-html` | The HTML report. See [HTML report](#html-report). |
| `<account-id>_bom_<timestamp>.xlsx`, `.docx` and `.html` | `--per-account-reports`, instead of the `multi_account_bom_*` files | One report for each account that has resources |
| `tag_compliance_<timestamp>.json` | A tag policy is active | Tag check results |
| `state/state_<timestamp>.json` | Every run, unless `--disable-state-management` | Snapshot of every resource found, with secret values masked. `metadata.tags.coverage_summary` counts, per account, how the listing calls ended (`ok`, `empty`, `denied`, `throttled`, `error`, `timeout`, and `out_of_scope` for services that `--account-services` left out). `metadata.tags.units_not_read` lists the listings that were not read (only when one failed), and `metadata.tags.inventag_version` names the InvenTag version that wrote the snapshot. Snapshots older than 30 days, or beyond the newest 100, are removed (`--state-retention-days`, `--state-max-snapshots`). |
| `state/metadata.json` | With snapshots | Index of snapshots: time, account, regions, resource count, checksum |
| `policy_findings_<timestamp>.json` | `--policy` (the default of `--policy-format`), `--finops-checks` with `--template`, or `inventag policy check --format json` | The result of checking policies on a snapshot. See [Policy findings](#policy-findings). |
| `policy_findings_<timestamp>.sarif`, `.xml` and `.md` | `--policy-format sarif`, `junit` or `markdown`, or the same words in `--format` of `inventag policy check` | The same result as SARIF 2.1.0, JUnit XML and Markdown. `junit` writes `.xml` and `markdown` writes `.md`. |
| `changelog_<timestamp>.md` | Second and later runs, unless `--no-generate-changelog` or `--disable-delta-detection` | What was added, removed or changed since the previous snapshot. See [Track changes](../guides/track-changes.md). |
| The file you name with `--audit-output` | When you ask for it | Every AWS operation the run called |
| `state/partial/<key>/<account-id>.json` | A run in which some accounts failed | Results of the accounts that finished, reused by `--resume` and removed after a complete run |

`<timestamp>` is `YYYYMMDD_HHMMSS`. Report, Word, changelog and tag compliance names use your computer's local time. The snapshot and the S3 folder use UTC. The `<timestamp>` of a `policy_findings_` file is the time stored in the snapshot that was checked (UTC), not the clock of the check.

The default workbook has a `raw_data.*` column for every API field, so its sheets can be wide. A snapshot is indented JSON and holds the whole `raw_data` of every resource, so it can be large. No option leaves the `raw_data.*` columns out or compresses a snapshot; both are planned for a later release.

## Excel report

**Without a template**, the workbook has:

- **Summary:** Service, Resource Count, Percentage, and a total.
- **One sheet per service** (for example `EC2`, `S3`, `VPC`), sorted by
  service name, with every field found on its resources, including flattened
  `raw_data.*` and `tags.*` columns. An API field that is a map keyed by IDs
  is one JSON cell. Rows are sorted by type, name and ID.
  Every row has a `source` column (`service-api`, `tagging-api` or
  `billing`: the API that returned it), a `sources` column (all of them,
  joined with `+`) and a `detail_level` column (`full` for rows from the
  service's own API, `identity` for the others).
- **Network Analysis** and **Security Analysis** sheets, only with
  `--enable-network-analysis` or `--enable-security-analysis`.
- **Cost Analysis** sheet, only with `--enable-cost-analysis`: estimated
  monthly costs from the AWS Pricing API, not your invoice, and a table of
  billed cost for each account and service from Cost Explorer. See
  [Cost Analysis sheet](#cost-analysis-sheet).
- **FinOps** sheet, the last sheet, only with `--finops-checks`: see
  [FinOps sheet and the `finops_checks` key](#finops-sheet-and-the-finops_checks-key).

Values of fields that often hold secrets, such as Lambda environment
variables, CloudFormation stack outputs, Glue trigger arguments, connection
strings and signed URLs, show `***REDACTED***` in every report, snapshot and log. The field
names stay. See [Feature status](../getting-started/status.md#what-inventag-finds-and-what-it-does-not).

**With a report template**, the layout follows the template:

- **Summary:** title, generation time, the number of accounts and regions, a
  Service / Resources / Share table and, with a tag policy, the compliance
  counts.
- **Resource sheets:** one per service, or one sheet with `layout:
  single-sheet`. Header rows are styled, frozen and filterable by default.
- **Tag Compliance** (with a tag policy): one row per resource in scope, then
  a table of rules with missing and invalid counts.

Sheet names follow Excel's rules: at most 31 characters, without
`[ ] : * ? / \`. Duplicate names get a number. Cell values that start with `=`
are stored as text, never as formulas. Rows are sorted by service, type,
name and ID.

Previews of each layout, made from real files, are in
[Built-in templates](../templates/catalogue.md).

## FinOps sheet and the `finops_checks` key

With `--finops-checks`, the default workbook ends with a `FinOps` sheet. Its
first line is a note, then come the listed results with the columns
`Check ID`, `Check`, `Result`, `Reason`, `Account`, `Region`, `Service`,
`Resource Type`, `Resource ID`, `Name` and `Observed`, sorted by check ID,
account, region and resource ID. A table of the counts per check (`Fail`,
`Not evaluated`, `Pass`) follows. With `--template`, no `FinOps` sheet is
written.

The command line writes no JSON file for these results. In Python, the result
of `CloudBOMGenerator.generate_multi_account_bom()` has the key
`finops_checks`, and so has the `metadata` of a JSON report written with the
`json` output format. Without the flag, the key is not there. The fields are
listed in [FinOps checks](../guides/finops-checks.md#the-finops_checks-result).

## FinOps costs sheet and the `finops_costs` key

With `--finops-cost-allocation`, the default workbook ends with a
`FinOps costs` sheet (after the `FinOps` sheet when both flags are on): a
note, then one row for each account, grouping and value, with the columns
`Account`, `Grouping`, `Value`, `Amount`, `Currency`, `Metric`, `Period start`,
`Period end` and `Status`. The result of
`CloudBOMGenerator.generate_multi_account_bom()` and the `metadata` of a JSON
report have the key `finops_costs`; the snapshot has
`metadata.tags.cost_allocation` (tables only, unless `--no-cost-in-snapshot`).
See [FinOps checks](../guides/finops-checks.md#cost-allocation-from-cost-explorer).

## Cost Analysis sheet

With `--enable-cost-analysis`, the default workbook has a `Cost Analysis`
sheet. Its first row says that the figures are estimates from the AWS Pricing
API and not your invoice. The tables follow in this order: `Summary`,
estimated monthly cost by service, the most expensive resources (top 50), the
cost trend, possibly forgotten resources and recommendations. Every table after
`Summary` is left out when it has no rows.

The cost trend table is titled "Billed cost by account and service, last two
full months (Cost Explorer; a service total, not a resource's cost)". It has
one row for each account and service, from that account's own Cost Explorer
bill, with the columns:

| Column | Content |
|---|---|
| `Account` | The account ID of the resources |
| `Service` | The service as the report names it, for example `EC2` or `S3` |
| `Resources` | How many resources of that service the account has in the report |
| `Earlier month` | The earlier of the two full months before the run, as `YYYY-MM` |
| `Billed (USD)` (first) | What Cost Explorer billed for the service in that month |
| `Later month` | The later month, as `YYYY-MM` |
| `Billed (USD)` (second) | What Cost Explorer billed for the service in the later month |
| `Change %` | The change from the earlier to the later month, rounded to one decimal. From a zero bill it is 100 when the later month is billed, else 0 |
| `Direction` | `increasing` or `decreasing`, or `stable` when the change is less than 5 percent either way |
| `Billing names counted` | The Cost Explorer service names that were added up in that row, separated by commas |

The amount columns show the unit that Cost Explorer returned: `Billed (USD)`
when every row has the same unit, else `Billed (unit as returned)` and each
cell then ends with its unit. A row is a service total in the account, not the
cost of one resource, and it is not divided among resources. A service's figure
is the sum of the billing names shown in its row. `EC2 - Other` (volumes, NAT
gateways, data transfer) is a separate billing name and is not in EC2's row;
`Amazon EC2 Container Registry (ECR)` is not in it either. An account whose
trend request was denied or failed, or that has no session, has no rows, and
the run says so in a warning. Months are the two full months before the run.

In Python, the same rows are `cost_analysis["cost_trends"]` of the result of
`CloudBOMGenerator.generate_multi_account_bom()`. Each entry has `account_id`,
`service`, `billing_names`, `resource_count`, `previous_month`,
`current_month`, `previous_monthly_cost`, `current_monthly_cost`,
`cost_change_percentage`, `trend_direction`, `alert_triggered` and `unit`.
Before v1.5.0, no sheet showed the trend; each entry of `cost_trends` named a
resource (`resource_id`) and held the service total divided by the number of
its resources. Those entries are gone:
code that reads `resource_id` from `cost_trends` must read one entry for each
account and service instead. See
[FinOps checks](../guides/finops-checks.md#the-cost-trend-of---enable-cost-analysis).

Not verified against real AWS: the bills a real account returns, including
what a management (payer) account and a member account each see.

## Policy findings

`inventag policy check`, `--policy` and `--finops-checks` with `--template`
write the result of checking policies on a state snapshot to files named
`policy_findings_<timestamp>.<extension>` in the output directory (the folder
of `--output-directory` for `inventag policy check`):

| Extension | Format | Written for |
|---|---|---|
| `.json` | The full result | `json` |
| `.sarif` | SARIF 2.1.0, for code scanning tools | `sarif` |
| `.xml` | JUnit XML, one test case for each policy | `junit` |
| `.md` | Markdown tables, at most 50 rows for each policy | `markdown` |

A scan writes `.json` unless `--policy-format` says otherwise.
`inventag policy check` prints text to the screen and writes no file unless
`--format` names one; it writes nothing when it exits with code 1 or 2. On Linux and macOS the files are readable and writable by their owner only (mode 0600), from a scan and from `inventag policy check`; a folder InvenTag creates for them is mode 0700, and an existing folder keeps its mode.

The JSON file has these top-level keys: `schema_version`, `inventag_version`,
`now`, `snapshot`, `baseline`, `policies`, `summary`, `findings`,
`not_evaluated_units`, `not_evaluated_policies` and `unused_waivers`. Keys are
sorted and the file ends with a newline. It holds no host name, user name,
absolute path or clock time, so the same snapshot and policies give the same
bytes. A JSON Schema for it is packaged with InvenTag
(`inventag/policy/outputs/schemas/policy-findings-1.json`); its `$id` is the
name `urn:inventag:schema:policy-findings:1`, not a web address.

- `findings` lists each row whose result is `fail`, `waived` or
  `not_evaluated`. A `pass` and a row that a policy does not select
  (`out_of_scope`) are counted in `summary` and in each policy's `counts`, not
  listed.
- A `not_evaluated` finding has a `reason`: `identity_only`, `field_missing`,
  `tags_not_read`, `listing_not_read`, `not_comparable`, `not_convertible` or
  `value_too_long`. A gap in the data is never a pass.
- `not_evaluated_units` lists the listings of the scan that were not read and
  that a policy would have needed. `unused_waivers` lists waivers that matched
  nothing, with `why`: `no match`, `expired`, `unknown policy` or
  `superseded`.
- `summary.exit_code` is 0, 7 or 8 from `inventag policy check`. On a scan it is the code the scan exits with: 0, 3, 4, 5, 6 or 7 (5, 6, 3 and 4 come before 7), and the last line of the text says the same.
- A value of a resource field is shown only with `--show-values`, and a masked
  value stays masked. SARIF and JUnit never carry a value.

In the text and Markdown forms, the last line says what the exit code stands
for, for example `Exit code 7: at least one finding failed at severity high or
higher.` With no threshold it reads `Exit code 0: findings are reported; no
threshold was set.` See [Exit codes](./cli.md#exit-codes).

On a scan with `--policy`, the last line gives the code the scan exits with: 7 when a finding failed at or above `--policy-fail-on` (a scan never exits with 8; only `inventag policy check` gives 8). 3, 4, 5 and 6 keep their meaning and win when they apply; the line is then one of these:

- `Exit code 3: the template's tag policy found violations (fail_on_tag_violations); this code comes before the policy check's code.`
- `Exit code 4: a security group rule is at or above --risk-threshold; this code comes before the policy check's code.`
- `Exit code 5: an account could not be scanned (--fail-on-account-error); this code comes before the policy check's code.`
- `Exit code 6: no resources were found (--fail-if-empty); this code comes before the policy check's code.`

Not verified: how GitHub code scanning shows the SARIF file, or how GitLab
shows the JUnit file. The tests compare the files with golden files, and the
SARIF file with a short schema that is packaged with InvenTag, not with the
full SARIF schema.

## Word report

**Without a template:** a title, an executive summary, a service table, and
up to 50 resources per service in six columns: Name, Id, Type, Region, Tags and Service. If no resource of the service has a name, the columns are Id, Type, Region, Tags, Service and Source Account Name.

**With a report template:** the sections listed in `word.sections`. Tables
have a header row that repeats on each page and is marked as a header for
screen readers. The logo, if any, carries alt text.

## HTML report

`--create-html` writes the report as one static HTML file,
`multi_account_bom_<timestamp>.html`, in the output folder, with the same name
stem as the Excel and Word files of the run. With `--per-account-reports`,
each account gets its own `<account-id>_bom_<timestamp>.html`. Open the file in
a web browser.

```bash
inventag --create-excel --create-html
```

- `--create-html` alone writes the HTML file only. With `--create-excel` or
  `--create-word`, the HTML file is written in addition to those reports.
- A run without `--create-html` writes no HTML file and is unchanged.
- When the run finds no resources, no HTML file is written, as for the Excel
  and Word reports.
- With `--s3-bucket`, the HTML file is uploaded with the other reports.
  InvenTag sets no content type on the upload. Not verified against real AWS:
  that a browser downloads the object from S3 instead of showing it.

**What the file holds**, in this order:

- **Contents:** links to the sections, with each service and its resource
  count.
- **Summary:** the accounts and regions in the report, the number of
  resources and services, the time the file was written, the run notes,
  resources by service (with a total) and resources by region.
- **Resources by service:** one closed section for each service. Open a
  section to see its resources. Its table has the same rows as the service's
  sheet in the default Excel report and seven columns: Resource (the name and
  the ID), Type, Region, Account, State, Created and Tags (the first three
  tags and how many more). Each column shows the first of a fixed list of
  fields that has a value, and is empty when the resource has none of them.
  Under each resource, **All fields** opens a list of every field of the
  resource's row in that sheet that has a value, with its column heading
  (including the `raw_data.*` and `tags.*` columns), in the sheet's column
  order. Empty fields are left out of the HTML file only; the Excel report
  does not change. Secret values are masked as `***REDACTED***` as in the
  Excel report.
- **Tag compliance:** the summary of a tag policy, only when the run checked
  one (for example with a tag-policy template).
- **Network analysis** and **Security analysis:** the VPC table and the
  security group table, only with `--enable-network-analysis` or
  `--enable-security-analysis`.
- **FinOps** and **FinOps costs:** the same tables as the Excel sheets, only
  with `--finops-checks` or `--finops-cost-allocation`. In the findings
  table, the sheet's `Check ID` and `Check` columns are one `Check` column
  (for example `FIN-001: Stopped instance`).
- **Coverage and errors:** the accounts, how the listing calls ended in each
  account (`ok`, `empty`, `denied` and the other outcomes), and the
  permissions that were denied. The `Read in part` column of the accounts
  table is `Yes` when the account stopped before the end of its scan or a
  listing in it was not read, the same accounts that a "Not read in account"
  run note names.

No table in the file has more than 10 columns. A table that would have more
(for example a table of denied permissions with many keys) is written as one
row for each cell, with the columns Row, Field and Value.

The file does not hold the Cost Analysis tables of `--enable-cost-analysis`
or the findings of `--policy` (those are in `policy_findings_<timestamp>.json`).
It has no sorting, filtering or charts.

**With a report template:** with `--template`, the HTML file has the layout
described above; the template's sections apply to the Excel and Word reports
only, and the run prints one warning that says so. With `--word-template` or
`--excel-template`, the HTML file uses that template's document title,
company name and logo (the Word template first). The logo must be a PNG or
JPEG file; it is embedded in the file. `--excel-template` with `--create-html`
alone stops with exit code 2, because no Excel report is written.

**Safety of the file:**

- Every value from your accounts (names, tags, settings) is escaped, so
  markup in a tag value shows as text and never runs. Text-direction and
  control characters are removed, so a value cannot show reversed or
  reordered.
- The file has no JavaScript and loads nothing from outside the file: no
  script, style sheet, font or image from another site. Its only links go to
  sections of the same file. Its only image is the template logo, embedded as
  a `data:` URI.
- The file carries this Content-Security-Policy, which tells the browser to
  load nothing else:
  `default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'`.
- The file is written whole or not at all, and is readable and writable by
  your user only, like the other reports.
- The run writes no value from your resources to the log because of this
  flag.

:::warning Keep the HTML file private

The HTML file holds data from your AWS accounts: resource names, IDs, tags
and settings. Treat it like the Excel report. Do not publish it on a website
or share it more widely than the Excel file.

:::

On a screen 768 pixels wide or less, each resource shows as a block of
labels and values instead of a table row. The file has print styles: they
hide the contents list, print every section and every **All fields** list
open, and ask the browser not to split a resource's row of the table across
pages. Because every list prints open, a large report prints to many pages
(173 A4 pages for 174 mocked resources).

The layout was checked by eye in Chromium (headless, through Playwright) with
mocked data: 1440 and 390 pixels wide, and printed to PDF. Not verified
against other browsers (Firefox, Safari, Edge) or a real phone: how the file
looks and prints.

The samples below come from an offline run against mocked AWS (sample data).

<!-- BEGIN EXAMPLE OUTPUT: outputs-html -->

```html title="multi_account_bom_20261112_090000.html (first lines)"
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src &#x27;none&#x27;; style-src &#x27;unsafe-inline&#x27;; img-src data:; base-uri &#x27;none&#x27;; form-action &#x27;none&#x27;">
<meta name="referrer" content="no-referrer">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AWS Resource Inventory - BOM Report</title>
```

```text title="multi_account_bom_20261112_090000.html (outline)"
AWS Resource Inventory - BOM Report
  Contents
  Summary
      table: Resources by service
      table: Resources by region
  Resources by service
    ATHENA (1) (closed section)
      table: ATHENA resources
    DYNAMODB (1) (closed section)
      table: DYNAMODB resources
    EC2 (4) (closed section)
      table: EC2 resources
    EVENTS (1) (closed section)
      table: EVENTS resources
    IAM (1) (closed section)
      table: IAM resources
    KMS (14) (closed section)
      table: KMS resources
    LAMBDA (1) (closed section)
      table: LAMBDA resources
    S3 (6) (closed section)
      table: S3 resources
    VPC (10) (closed section)
      table: VPC resources
  Coverage and errors
      table: Accounts
      table: Listings by outcome
```

<!-- END EXAMPLE OUTPUT: outputs-html -->

## Tag compliance JSON

<!-- BEGIN EXAMPLE OUTPUT: outputs-json -->

```json title="tag_compliance_20261112_090000.json (one resource shown)"
{
  "policy": "finops-cost-allocation",
  "description": "Requires CostCenter, Owner, Project and Environment so spend can be allocated.",
  "summary": {
    "checked": 23,
    "compliant": 1,
    "non_compliant": 22,
    "out_of_scope": 14,
    "percent_compliant": 4.3,
    "missing_by_key": {
      "CostCenter": 20,
      "Owner": 17,
      "Project": 21,
      "Environment": 17
    },
    "invalid_by_key": {
      "CostCenter": 1,
      "Owner": 0,
      "Project": 0,
      "Environment": 1
    }
  },
  "non_compliant_resources": [
    {
      "account": "123456789012",
      "service": "S3",
      "resource_type": "Bucket",
      "resource_id": "acme-reports",
      "arn": "arn:aws:s3:::acme-reports",
      "region": "us-east-1",
      "missing": [],
      "invalid": [
        "CostCenter: '1234' does not match CC-[0-9]{4}",
        "Environment: 'Production' is not one of prod, staging, dev, test, sandbox"
      ]
    }
  ]
}
```

<!-- END EXAMPLE OUTPUT: outputs-json -->

## Snapshots

<!-- BEGIN EXAMPLE OUTPUT: changes-tree -->

```text title="bom_output/ after two runs (reports omitted)"
bom_output/changelog_20261112_090100.md
bom_output/state/metadata.json
bom_output/state/state_20261112_090000.json
bom_output/state/state_20261112_090100.json
```

<!-- END EXAMPLE OUTPUT: changes-tree -->

<!-- BEGIN EXAMPLE OUTPUT: changes-snapshot -->

```json title="state/state_<timestamp>.json (structure)"
{
  "top_level_keys": [
    "compliance_data",
    "metadata",
    "network_analysis",
    "resources",
    "security_analysis"
  ],
  "one_resource": {
    "service": "S3",
    "resource_type": "Bucket",
    "resource_id": "acme-app-logs",
    "arn": "arn:aws:s3:::acme-app-logs",
    "region": "us-east-1",
    "tags": {
      "Environment": "prod",
      "Owner": "platform",
      "CostCenter": "CC-1001",
      "Project": "storefront",
      "DataClassification": "internal"
    },
    "source_account_id": "123456789012"
  }
}
```

<!-- END EXAMPLE OUTPUT: changes-snapshot -->

## Audit JSON

<!-- BEGIN EXAMPLE OUTPUT: audit-json -->

```json title="audit.json (first operations shown)"
{
  "read_only_enforced": true,
  "started_at": "2026-11-12T09:00:00+00:00",
  "generated_at": "2026-11-12T09:00:00+00:00",
  "allowed_prefixes": [
    "List",
    "Describe",
    "Get",
    "Head",
    "Lookup",
    "Search",
    "BatchGet"
  ],
  "total_calls": 93,
  "allowed_calls": 93,
  "blocked_calls": 0,
  "operations": [
    {
      "service": "acm",
      "operation": "ListCertificates",
      "allowed": true,
      "count": 1
    },
    {
      "service": "apigateway",
      "operation": "GetRestApis",
      "allowed": true,
      "count": 1
    },
    {
      "service": "appsync",
      "operation": "ListGraphqlApis",
      "allowed": true,
      "count": 1
    },
    {
      "service": "athena",
      "operation": "ListWorkGroups",
      "allowed": true,
      "count": 1
    },
    {
      "service": "autoscaling",
      "operation": "DescribeAutoScalingGroups",
      "allowed": true,
      "count": 1
    },
    {
      "service": "backup",
      "operation": "ListBackupVaults",
      "allowed": true,
      "count": 1
    },
    "..."
  ],
  "blocked": []
}
```

<!-- END EXAMPLE OUTPUT: audit-json -->

## S3 objects

With `--s3-bucket acme-inventory-reports --s3-key-prefix bom-reports/`, each run
puts its files under a folder named after the run:

<!-- BEGIN EXAMPLE OUTPUT: s3-keys -->

```text title="Objects in s3://acme-inventory-reports"
bom-reports/20261112_090000/multi_account_bom_20261112_090000.xlsx
```

<!-- END EXAMPLE OUTPUT: s3-keys -->

## Terminal output

Without `--verbose`, a run prints warnings, errors and the files written. With
a template, each file is printed as `Wrote <path>`, followed by a one-line tag
policy summary when a policy is active. Without a template, the default report is printed as `Data exported to <path>`, and with `--create-html` the HTML file has its own `Data exported to <path>` line. With `--policy`, the policy summary is always printed; the line `Policy findings: <path>` is logged at INFO level and shows only with `--verbose`. With no option at all, `inventag` prints the help page and exits with code 2.

## Exit codes

See [Command-line reference](./cli.md#exit-codes).
