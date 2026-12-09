---
title: 功能狀態與已知限制
sidebar_label: 功能狀態
description: 目前發行版中哪些 InvenTag 功能可用、哪些只是部分可用、哪些引數會報錯停止，以及在依賴它之前需要了解的具體限制、費用和風險。
sidebar_position: 5
---

# 功能狀態與已知限制

**適合誰閱讀：** 打算把 InvenTag 用於真實工作的人。

**讀完後你會了解：** 哪些功能可用、它們在哪裡止步、哪些引數會報錯停止，
以及每項限制該怎麼應對。

這一頁刻意寫得直白。本頁描述的是目前發行版；[更新日誌](https://github.com/habhabhabs/inventag-aws/blob/main/CHANGELOG.md)列出了每個發行版的變化。下面每一項都有離線測試或針對模擬 AWS（moto）的執行作為證明。**沒有任何測試在真實的 AWS 帳戶上執行過。** 凡是某一項取決於真實 AWS 的行為，本頁都會明說。如果你修復或改動了其中一項，請在同一個提取要求中更新本頁。

## 測試了什麼 {#what-is-tested}

[測試](../security/tests.md)頁面列出了針對模擬 AWS（moto）的離線測試，以及每個測試檢查什麼。本文件中沒有任何測試證明的陳述，會帶有一條以「未針對」開頭的說明。

## 有限制的引數 {#flags-with-a-limit}

| 引數 | 實際會發生什麼 |
|---|---|
| `--enable-cost-analysis` | 增加一個 Cost Analysis 工作表和四個 `forgotten_analysis.*` 欄，其中的估算值來自 AWS Pricing API，不是你的帳單，並且會額外發出 Cost Explorer、Pricing 和 CloudWatch 呼叫（參見[費用](#costs)）。 |
| `--compliance-standard` | 以結束代碼 2 停止，因為像 SOC 2 這樣的標準無法從資源清單中檢查；請改用標籤策略範本。 |
| `--create-google-docs`、`--create-google-sheets` | 只針對模擬的 Google 客戶端驗證過。參見 [Google Sheets 和 Docs](../guides/google-sheets-and-docs.md#what-is-not-verified)。 |
| `--create-html` | HTML 報告只有一種固定版面配置（報告範本的各個部分只用於 Excel 和 Word），沒有 Cost Analysis 表格和 `--policy` 的發現項，也沒有排序或篩選。未針對 Chromium 以外的瀏覽器驗證：檔案的外觀和列印效果。參見 [HTML 報告](../reference/outputs.md#html-report)。 |
| `--finops-cost-allocation` | 使用與 AWS 應答形式相同的 Cost Explorer 應答測試過，沒有針對真實的 AWS 測試。標籤鍵只有在付費帳戶中被啟用為成本分配標籤之後才會顯示支出，成員帳戶看到的可能比付費帳戶少（未驗證）。參見 [成本分配](../guides/finops-checks.md#cost-allocation-from-cost-explorer)。 |
| `--finops-checks` | `FIN-004` 列出已停止的例項，不論它已停止多久，因為例項列表中沒有可靠的停止時間。`FIN-005` 不讀取目標的健康狀態，所以目標全部不健康的負載均衡器結果為 pass。使用 `--template` 時不寫出工作表：檢查在狀態快照上執行，發現項寫入 `policy_findings_<timestamp>.json`。不使用 `--template` 時，結果只在 Excel 工作表中，沒有 JSON 檔案。參見 [FinOps 檢查](../guides/finops-checks.md#what-the-checks-cannot-see)。 |
| `--policy`、`--policy-waivers`、`--policy-fail-on`、`--policy-format`、`inventag policy` | 已離線測試，使用的是模擬帳戶和手寫的快照，沒有針對真實 AWS 測試。策略讀取掃描放在列上的欄位，所以無法判斷掃描沒有顯示的欄位。資料未被讀取的列是 `not_evaluated`，從不算通過。掃描因策略最多以結束代碼 7 結束；只有 `inventag policy check` 會以結束代碼 8 結束。見 [`policy` 子命令](../reference/cli.md#policy-subcommands)和[策略發現項](../reference/outputs.md#policy-findings)。 |
| `--enable-production-safety`、`--security-validation`、`--enforce-read-only` | 保留下來，讓舊命令仍能執行。唯讀防護始終開啟。 |
| `--disable-production-safety` | 以結束代碼 2 停止，因為唯讀防護無法關閉。 |

```bash title="Terminal"
inventag --create-google-docs
```

```text title="輸出"
inventag - WARNING -   - No account specification method provided. Using default AWS credentials.
inventag: error: Google: Google output needs libraries that are not installed (google.auth). Install the Google libraries with: pip install "inventag-aws[google]"
(exit code 2)
```

```bash title="Terminal"
inventag --risk-threshold HIGH
```

```text title="輸出"
inventag: error: --risk-threshold: needs --enable-security-analysis, which produces the risk levels it checks.
(exit code 2)
```

```bash title="Terminal"
inventag --compliance-standard soc2
```

```text title="輸出"
inventag: error: --compliance-standard: Compliance-standard enforcement is not implemented yet; the option has never changed InvenTag's behaviour. InvenTag does not assess compliance. To check your tags against a built-in baseline, run: inventag --template security-baseline --create-excel
(exit code 2)
```

```bash title="Terminal"
inventag --disable-production-safety
```

```text title="輸出"
inventag: error: --disable-production-safety: The read-only guard cannot be disabled from the CLI: InvenTag only needs read access, so non-read AWS calls are always blocked. Remove this option; nothing else is needed. To see which calls are allowed, run: inventag --validate-operations ec2:DescribeInstances
(exit code 2)
```

## InvenTag 能找到什麼，不能找到什麼 {#what-inventag-finds-and-what-it-does-not}

- **有自己發現程式碼的服務（46 個）：** VPC（VPC、子網、安全組、網際網路閘道器和 NAT 閘道器、路由表、網路 ACL、
  彈性 IP 地址）、EC2（例項、卷、快照、金鑰對）、S3、RDS、Lambda、ELB、ELBv2、IAM、CloudFront、
  Route 53、KMS、CloudWatch、ECS（叢集，以及每個叢集中的服務）、EKS、SNS、SQS、DynamoDB、
  API Gateway、Glue、WorkMail、CloudFormation、ACM、CloudTrail、EventBridge、ElastiCache、
  Redshift、Redshift Serverless、OpenSearch、EFS、ECR、Step Functions、Kinesis、Firehose、
  Secrets Manager（僅名稱）、Systems Manager 引數（僅名稱）、Auto Scaling 組、Backup 保管庫、
  Cognito 使用者池、CodeBuild、CodePipeline、Athena 工作組、EMR、MSK、AppSync、Elastic Beanstalk
  和 WAF Web ACL。
- **其他所有服務**只有在 Resource Groups Tagging API 返回時才會出現，因此其他服務中沒有標籤的資源會缺失。使用 `--fallback-display auto`（預設值）時，這類資源只在其自身發現程式碼沒有結果的服務中顯示；`--fallback-display always` 會顯示全部。
- **不收集：** 機密值、引數值、物件內容或任何其他資料，因為唯讀防護會阻止返回這些內容的呼叫。
- **允許的回應中的機密值會被遮蓋。** 有些讀取呼叫會在設定旁邊返回機密。常用於存放機密的欄位，其值在報告、
  JSON 輸出、狀態快照、續掃檢查點和日誌中會被替換為 `***REDACTED***`：Lambda 和 App Runner 環境變數、
  ECS 和 CodeBuild 環境值、EC2 使用者資料、CloudFormation 引數值、堆疊輸出值和堆疊集範本正文、
  Glue 作業、觸發器和作業執行引數以及連線屬性、EMR on EKS 作業引數、WorkSpaces Thin Client 啟用碼、
  DMS 證書錢包、連線字串、簽名 URL、下載和上傳 URL、Splunk HEC、Grafana 和加入權杖，
  以及任何名稱類似 password、secret、token、access token 或 refresh token、private key 或 credentials 的欄位，
  在 JSON 文字中也是如此。名稱會保留。
- **其他欄位中的機密不會被發現：** 描述、標籤、其他自由文字欄位或 AWS 以後新增的欄位中的機密，會按原樣複製到報告中，因為遮蓋是按欄位名稱進行的。
- **標籤按原樣顯示**，即使標籤鍵看起來像機密，例如 `password`。
- **v1.2.0 之前的版本寫出的報告和快照可能包含機密值**，因此請刪除舊的 `bom_output/` 資料夾和共享副本，或限制其存取。
- **全域性服務**（IAM、S3 儲存貯體列表、CloudFront、Route 53、用於 CloudFront 的 WAF Web ACL，以及
  CloudFront 使用的 ACM 證書）每個帳戶只從 `us-east-1`（中國為 `cn-north-1`，GovCloud 為
  `us-gov-west-1`）讀取一次，無論你選擇哪些區域。它們的區域欄顯示 `global`；S3 儲存貯體保留自己的區域。
  參見[執行掃描](../guides/run-a-scan.md)。
- **區域。** 沒有 `--account-regions` 時，InvenTag 向 EC2 查詢帳戶中已啟用的區域。如果
  `ec2:DescribeRegions` 失敗，它會查詢 `account:ListRegions`；如果這也失敗，它會嘗試該分割槽的每個區域，
  並跳過未透過存取檢查的區域。未透過存取檢查的區域會被跳過並記錄警告，執行仍然成功。

## 執行出錯時 {#when-a-run-goes-wrong}

- **一個帳戶失敗，其他帳戶正常：** 執行以結束代碼 0 結束；傳入 `--fail-on-account-error` 時以結束代碼 5 結束。
- **所有帳戶都失敗：** 執行以結束代碼 1 結束，使用 `--fail-on-account-error` 時也是如此；除非這些帳戶是因超時而失敗，否則不寫報告，超時時報告會列出已找到的資源。
- **帳戶超時：** 它算作失敗，超時前找到的資源保留在報告中。帳戶被放棄時仍在等待的呼叫不會被重試，也不會讓程序繼續存活：報告寫出後執行隨即結束。未針對真實 AWS 驗證：真實的掛起端點（測試在 moto 中掛起一個呼叫）。
- **沒有找到資源，或篩選條件把它們全部去掉了：** 不使用 `--template` 時 InvenTag 不寫報告，使用 `--template` 時寫出一份空報告；除非你傳入 `--fail-if-empty`（結束代碼 6），否則執行以結束代碼 0 結束。
- **範圍內沒有任何資源的標籤策略**會報告 `0 of 0 resources compliant (100.0%)`，儘管什麼都沒有檢查。
- **你沒有權限的服務**會被跳過並記錄一條警告；只有 Resource Groups Tagging API 返回時，它的資源才會出現。
- **因其他原因失敗的列出呼叫**（重試後仍被限流，或出現錯誤）會記為一條警告，並計入快照（`metadata.tags.coverage_summary`）。
- **帳戶中的所有呼叫都被拒絕：** 該帳戶不算失敗，執行以結束代碼 0 結束。使用 `--fail-on-account-error` 時，如果某個帳戶的每個列舉都被拒絕，它仍算作已掃描，執行以結束代碼 0 結束。要讓 CI 作業在什麼都讀不到時失敗，請加上 `--fail-if-empty`。
- **執行無權使用某個 IAM 操作：** 執行備註中，每個帳戶會輸出一列 `Permissions:`，當上傳被拒絕時還會為上傳報告的身份輸出一行，並且 `permissions_denied` 列表會寫入 `--audit-output` 檔案（見[僅使用 ReadOnlyAccess 執行](../guides/read-only-access.md#run-with-only-readonlyaccess)）。這一行不會列出 `ec2:DescribeRegions` 或 `account:ListRegions`，帶 KMS 金鑰的上傳失敗時只會列出 `s3:PutObject`。

  未針對真實的 AWS 驗證：帶 KMS 金鑰的上傳被拒絕時，S3 會點名哪個操作。
- **從 v1.1.4 升級後的第一份變更報告**會把新覆蓋服務的資源列為新增，儘管它們之前就存在。
- **掃描過程中會話過期**時，報告只包含會話過期前讀取到的內容，執行以結束代碼 0 結束，使用 `--fail-on-account-error` 時也是如此。未針對真實的 AWS 驗證：會話過期時 AWS 返回的錯誤程式碼。
- **掃描開始時會話已經過期**時，不會生成報告檔案，結束代碼為 0。
- **Cost Explorer 存取被拒絕或被限流：** 執行在沒有帳單資料的情況下繼續，並輸出一條指明原因的警告。AWS 錯誤文字只在使用 `--debug` 或 `-vv` 時顯示。
- **`--account-processing-timeout` 小於 1200 秒時，** 每次 Cost Explorer 呼叫在連線和讀取時最多等待該限制的四十分之一，且至少 5 秒，共嘗試兩次。如果它沒有及時回應，帳戶仍會被掃描，並且執行備註（Run notes）會指出其帳單資料缺失。未針對真實的 AWS 驗證：回應緩慢的 Cost Explorer 會在該上限內以超時結束。
- **被唯讀防護阻止的呼叫**如果發生在列出呼叫中，該列出會被跳過並輸出一行錯誤，執行仍以結束代碼 0 結束。
- **S3 上傳失敗**會讓整個執行以結束代碼 1 結束，此時報告已寫到本地。
- **某個報告格式寫入失敗**會讓執行以結束代碼 1 結束，並且不會向 S3 上傳任何檔案，已寫出的格式也不會上傳。
- **無法儲存的快照**（或失敗的快照列表、變更報告）會在執行摘要之後的說明中列出，並給出要檢查的資料夾，執行仍以結束代碼 0 結束。
- **與 `--template` 一起使用的 Google 輸出**會被跳過，執行以結束代碼 0 結束。
- **有些無效值以結束代碼 1 而不是 2 停止，** 例如 `--max-concurrent-accounts 0` 或
  `--account-processing-timeout 0`。`--concurrency` 的值超出 1 到 256 時，以結束代碼 2 停止。
- **帳戶檔案 `settings` 塊中的值會覆蓋對應的命令列引數，** 例如 `max_concurrent_accounts`。
- **使用 `--s3-bucket` 時結果為空**會讓執行以結束代碼 1 結束，並輸出 `Nothing to upload to s3://<bucket>/<prefix>/: the run wrote no report file because there are no resources to report.`，使用 `--fail-if-empty` 時也是如此。
- **`--account-regions` 中輸入錯誤的區域名稱**只會被指出一次，並附上列出有效區域的命令，執行以結束代碼 0 結束。其他區域正常時，報告會不含該區域寫出，並且執行備註會說明這一點。
- **帳戶檔案中帳戶 ID 相同的第二個條目**會被丟棄並給出一條警告，因此它的區域不會被掃描。
- **兩個同時使用同一輸出資料夾的執行**不會被阻止。
- **帶有值有誤的 `--bom-config` 檔案的 `--validate-config-only`** 會輸出一條警告並以結束代碼 0 結束，而真正執行時會以結束代碼 1 停止。
- **缺少頂層鍵 `service_descriptions` 的服務描述檔案**能透過 `--validate-config-only`，只給出一條警告並以結束代碼 0 結束；執行時它會被忽略，日誌中記錄一條錯誤，並使用內建描述。
- **`inventag --validate-operations` 把 `apigateway:GetApiKeys` 和 `ec2:DescribeInstanceAttribute` 顯示為 ALLOWED**，並附上防護適用的規則（`blocked when includeValues=true`、`blocked when Attribute=userdata`），結束代碼為 0，因為只有帶該引數呼叫它們時，防護才會攔截。

## 費用 {#costs}

預設情況下，發現過程會為每個帳戶呼叫一次 Cost Explorer 的 `GetCostAndUsage` API。該請求覆蓋從當月第一天之前 30 天到今天的時間段，計費驗證和支出欄都讀取它，因此只在這段時間內產生費用的服務也算作已計費。AWS 對每次 Cost Explorer 請求收費：
請參閱最新的
[Cost Explorer 定價](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/)。

一次執行中的 Cost Explorer 請求：帳單驗證（預設開啟）每個帳戶最多一次，使用 `--enable-cost-analysis` 時成本趨勢每個帳戶再多最多 2 次，每次都使用該帳戶自己的憑證讀取。單帳戶執行同時使用兩者時最多發出 3 次；使用 `--no-billing-validation` 時最多發出 2 次。被限流的請求會重試，總共最多 10 次嘗試，每次重試都是一次新的請求。AWS 對每次請求收費。發現開始之前，每次呼叫 Cost Explorer 的執行都會以警告形式給出這個次數（不含重試）。例如 `Cost Explorer: up to 3 request(s) in this run (billing validation: 1; cost trend: 2). AWS charges for each.`

- `--no-billing-validation` 會停止這些呼叫，此時報告裡沒有可供對比的計費資料。
- `--enable-cost-analysis` 也會呼叫 Cost Explorer，即使加上 `--no-billing-validation` 也是如此。它還會發出 Pricing 和 CloudWatch 呼叫，次數取決於你的資源。每個不同的價格查詢只發出一次，之後重複使用，因此 Pricing 呼叫次數隨不同資源型別和規格的數量增長，而不是隨資源數量增長。
- 成本趨勢用每個帳戶自己的憑證讀取該帳戶的帳單，並比較執行之前的兩個完整月份。對於答覆能放進一頁的帳戶，第一次請求就夠了（未針對真實 AWS 驗證）；第二次請求讀取答覆的下一頁。如果答覆的頁數超過這個數量，每個帳戶會有一則警告，說明後面頁上的服務沒有趨勢。請求被拒絕或失敗的帳戶沒有趨勢，執行會用一則警告說明。
- 服務按其計費名稱在帳單中查詢，所以 S3、SQS 和 SNS 有趨勢，EC2 的數字不包含 ECR。`EC2 - Other`（磁碟區、NAT 閘道、資料傳輸）是單獨的計費名稱，不在 EC2 的數字中。一個服務的數字是該帳戶和服務的總額，在 Cost Analysis 工作表中只顯示一次；它不是某個資源的成本，也不會在資源之間分攤。見 [Cost Analysis 工作表](../reference/outputs.md#cost-analysis-sheet)。
- 在 v1.5.0 之前，趨勢只讀取一份帳單，使用第一個帳戶的憑證，涵蓋所有帳戶的資源，結果中每個資源一個項目（`cost_analysis["cost_trends"]`；沒有工作表顯示它）。這類執行的數字與現在的數字不可比較。

未針對真實的 AWS 驗證：`--enable-cost-analysis` 的成本估算。

未針對真實的 AWS 驗證：AWS 計費的請求次數，以及 AWS 是否對重試計費。

InvenTag 會把被限流的呼叫最多重試 10 次（standard 重試模式）；`AWS_RETRY_MODE` 和 `AWS_MAX_ATTEMPTS` 可以覆蓋這一設定。

## 效能與限制 {#performance-and-limits}

- InvenTag 沒有針對真實帳戶的基準資料，掃描會為每個服務在每個區域發出一組呼叫。
- 針對 moto（在程序內執行，因此沒有網路時間），`scripts/benchmark_scan.py --scale 60` 在一個區域中掃描了 10,948 個資源，發出了 2,053 次 API 呼叫：1,200 次 `s3:GetBucketLocation` 呼叫（每個儲存貯體一次）、600 次 `lambda:GetFunctionConfiguration` 呼叫（每個函式一次）、150 次 Resource Groups Tagging API 呼叫，以及 103 次其他呼叫。對真實帳戶有用的是呼叫次數。
- 預設同時掃描四個帳戶（`--max-concurrent-accounts`）。每個帳戶從開始掃描起有 1800 秒
  （`--account-processing-timeout`）。
- 一次執行最多有 64 個 AWS 請求在途（`--concurrency`），一個帳戶最多 16 個，同一個帳戶、同一個區域、同一個服務最多 4 個。收到限流回應後，InvenTag 會降低該服務和區域的上限。見[併發](../guides/run-a-scan.md#concurrency)。

  未針對真實的 AWS 驗證：平行請求帶來的任何提速，以及請求上限和限流回應之後的暫停在真實 AWS 速率限制下如何表現。
- 日誌行的順序和其中的時間戳在每次執行中可能不同。檔案不依賴執行緒的時間。
- 當有些帳戶失敗時，已完成帳戶的結果會被儲存。在 24 小時內（`--resume-max-age-hours`）用 `--resume`
  執行同一條命令，只掃描其他帳戶。
- Excel 工作表名稱會被截斷為 31 個字元，Excel 不允許的字元會變成 `-`，重複的名稱會加上 ` (2)`，日誌會列出每個被改名的工作表。
- Word 表格預設每個服務最多顯示 50 個資源（`max_rows`）。
- 當執行儲存快照時，InvenTag 會刪除 `bom_output/state/` 中超過 30 天或超出最新 100 個的快照。
  剛寫入的快照和與之比較的快照永遠不會被刪除。用 `--state-retention-days` 和 `--state-max-snapshots`
  修改這些限制，或用 `none` 保留全部。
- 網路分析不會把 EFS 檔案系統計為 VPC 或子網的關聯資源：它的掛載目標需要 `elasticfilesystem:DescribeMountTargets`，而唯讀策略沒有授予該權限。
- 服務屬性補充（BOM 設定中的 `enable_service_enrichment`）不會執行；報告包含發現過程返回的欄位。
- 在範本報告中，如果 AWS 沒有為資源返回 `Name` 欄位或 `Name` 標籤，Name 列為空；ID 欄用於識別該資源。
  對於 Lambda 函式、IAM 角色和 KMS 別名，範本報告會把 ID 顯示為名稱。

- 在 Intel Mac 上，`pip install inventag-aws` 會編譯 cryptography 庫，因為從版本 50 起，cryptography 不再為 Intel Mac 發佈現成的建置。這需要 Rust 工具鏈。

  未針對 Intel Mac 驗證：`pip install inventag-aws`。

## 安全說明 {#security-notes}

- **仍然使用唯讀 IAM 身份。** 防護會阻止寫入呼叫，而你的 IAM（身份和存取管理）策略是第二道獨立的安全網。
  參見[設定唯讀存取](../guides/read-only-access.md)。
- **除錯日誌預設經過脫敏：** 會話權杖、金鑰、簽名以及上面列出的機密值都會被遮蓋。仍請把除錯日誌當作敏感資訊。使用 `--debug` 或 `-vv` 時，AWS 在會被遮蓋的欄位名下以對應形式返回的機密，或以 XML 列表（`<member>` 項）形式返回的機密，可能出現在日誌檔案中。
- 少數 AWS 回應會在僅名為 `Url` 的欄位中包含 URL；InvenTag 不呼叫這些操作，也不遮蓋該欄位名。
- **唯讀防護按名稱識別操作。** 較新的 AWS SDK 新增的操作，只要名稱以讀取類字首開頭就會被允許，直到某個 InvenTag 發行版為它命名。見[安全](../security/index.md)。
- **兩個庫函式可以寫入 AWS**，前提是從你自己的 Python 程式碼中呼叫（CLI 不會呼叫它們）：
  `CredentialManager.setup_cross_account_roles()` 只在 `allow_iam_writes=True` 時執行，S3 生命週期輔助函式
  只在 `allow_bucket_writes=True` 時執行。在 CLI 執行中，唯讀防護會阻止這兩者。
- **從你自己的 Python 程式碼中使用 `CloudBOMGenerator`** 不會安裝唯讀防護。只有 `inventag` 命令會安裝。
- **設定範本可以設定輸出資料夾以及要掃描的帳戶和角色。** 只使用你信任的範本。
- **擔任角色的會話不會重新整理**，因此持續時間超過會話的帳戶掃描會遇到權杖過期。

  未針對真實的 AWS 驗證：擔任角色的會話持續一小時。
- **MFA 只能透過 AWS 設定檔（`mfa_serial`）使用**，不支援帳戶檔案中的 `role_arn` 條目。

  未針對真實的 MFA 裝置驗證：透過帶 `mfa_serial` 的 AWS 設定檔使用 MFA。

## 測試與軟體物料清單 {#tests-and-the-software-bill-of-materials}

測試套件和依賴清單有各自的頁面：
[測試](../security/tests.md)和
[軟體物料清單](../security/sbom.md)。
