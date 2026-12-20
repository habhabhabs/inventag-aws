---
title: 安全
description: 如何報告 InvenTag 的漏洞、應使用哪些 Python 版本、依賴項如何檢查，以及發生供應鏈事件後該怎麼做。
sidebar_position: 1
---

# 安全

**適合誰閱讀：** 安全審查人員，以及針對生產帳戶執行 InvenTag 的任何人。

**讀完後你會了解：** 如何報告問題、InvenTag 的依賴項如何檢查，以及出現問題時如何限制損失。

## 報告漏洞 {#report-a-vulnerability}

請不要把漏洞利用的細節發佈在公開的 issue 中。

本儲存庫目前還沒有 `SECURITY.md` 檔案，也沒有設定 GitHub 的私密漏洞報告（2026 年 11 月檢查）。
在設定之前，請開一個標題為「Security contact request」的
[issue](https://github.com/habhabhabs/inventag-aws/issues)，不要寫任何技術細節，
並向維護者索取一個私密的聯絡渠道。

## InvenTag 如何處理你的帳戶 {#what-inventag-does-with-your-accounts}

- **它唯讀取，除了一次由你要求的上傳。** 唯一的例外是把它自己的報告檔案上傳到你的 S3 儲存貯體，而且僅在你傳入 `--s3-bucket` 時才會這樣做。唯讀防護會在每個 AWS 呼叫發出之前檢查它。它會攔截所有非讀取的呼叫，
  以及會返回機密或資料的讀取，例如 `secretsmanager:GetSecretValue`、`s3:GetObject`、
  `cloudformation:GetTemplate` 或 `ec2:GetLaunchTemplateData`。當引數要求返回機密時
  （帶 `includeValue` 的 API 金鑰、針對 `userData` 的 `ec2:DescribeInstanceAttribute`、
  帶 `withSecret` 的 `datazone:GetConnection`、帶 `includeAgreement` 的 `endusermessaging:GetAgreementAcceptance`），它也會攔截原本允許的操作，預簽名 URL 中也是如此；它還會檢查預簽名 URL 和資料庫認證權杖，這些在簽名時不會呼叫 AWS。
  它還會攔截返回簽名 URL、檔案或文件正文、命令輸出或含有機密的已儲存定義的讀取（例如 `ssm:GetDocument`、
  `ssm:GetCommandInvocation`、API Gateway 匯出、Data Pipeline 定義，以及 Support 和 Connect 附件），
  以及會建立身份的 `cognito-identity:GetId`。它還會攔截 `sts:GetWebIdentityToken`、`sts:GetScopedCredentials`、
  `stepfunctions:GetActivityTask`、Lake Formation 的四個 `GetTemporary...Credentials` 呼叫，
  以及 `payment-cryptography:GetParametersForImport` 和 `GetParametersForExport`：
  它們的名稱看起來像讀取，但它們會簽發權杖、憑證或金鑰材料，或者領取一個正在等待處理的活動任務。拒絕列表中的每個條目都會與 AWS SDK 的操作列表進行核對。
  它始終開啟。它還按名稱阻止簽發權杖、憑證、簽名 URL 或會話的操作，以及返回客戶內容的操作，例如 `quicksight:GetSessionEmbedUrl`、`gameliftstreams:GetStreamUrl`、`polly:GetVoice` 和 `opensearchmemory:GetMemory`。 防護按名稱識別操作。較新的 AWS SDK 新增的操作，只要名稱以讀取類字首開頭就會被允許，直到某個 InvenTag 發行版為它命名。
- **登入仍然可用。** 防護允許 AWS SDK 把 IAM Identity Center（SSO）、Web 身份或 `aws login`
  權杖換成憑證。它只允許以下四個未簽名的呼叫：`sso:GetRoleCredentials`、
  `sso-oidc:CreateToken`、`sts:AssumeRoleWithWebIdentity` 和 `signin:CreateOAuth2Token`。
  已簽名的客戶端發出同樣的呼叫會被攔截。

  未針對 AWS IAM Identity Center 驗證：真實 SDK 發出的登入呼叫。
- **它會遮蓋允許的回應中的機密值。** 常用於存放機密的欄位（例如 Lambda 環境變數、EC2 使用者資料或
  CloudFormation 引數值）的值，在報告、快照和日誌中會變成 `***REDACTED***`。這也包括 VPN 隧道的預共享金鑰
  （`PreSharedKey`）、IVS 的 `passphrase` 值、CodePipeline Webhook 的機密權杖（`SecretToken`）
  以及其他有文件說明的權杖，例如任務、回撥、裝置和 Web 身份權杖。名稱會保留。
  參見[功能狀態](../getting-started/status.md#what-inventag-finds-and-what-it-does-not)。
- **它不傳送使用資料。** InvenTag 沒有遙測。命令列工具只與 AWS 通訊，使用 Google 選項時也會與 Google 通訊。
  Python 庫中可選的 CI 輔助功能可以向 Slack、Microsoft Teams 或 Prometheus Pushgateway 傳送訊息，
  但只會傳送到你自己設定的地址。
- **它的檔案是私有的。** 報告、快照和日誌建立時只有你的使用者可讀。

  未針對 Windows 驗證：檔案只有你的使用者可讀。
- **它的日誌會隱藏機密。** 會話權杖、金鑰、請求籤名以及上面提到的被遮蓋的值都會被隱藏，即使使用 `--debug` 或 `-vv` 也是如此。已知有兩個例外：使用 `--debug` 或 `-vv` 時，AWS 在會被遮蓋的欄位名下以對應形式返回的機密，或以 XML 列表（`<member>` 項）形式返回的機密，可能出現在日誌檔案中。見[功能狀態](../getting-started/status.md#security-notes)。

你可以用 `--audit-output audit.json` 檢查一次執行做了什麼，用 `--validate-operations`
檢查防護允許什麼：

```text title="輸出"
ALLOWED  ec2:DescribeInstances (read-only prefix)
ALLOWED  s3:GetBucketTagging (read-only prefix)
BLOCKED  s3:PutObject (operation is not on the read-only allowlist)
BLOCKED  secretsmanager:GetSecretValue (operation returns secrets, signed URLs or customer data)
```

```bash title="Terminal"
echo $?
```

```text title="輸出"
1
```

## 使用受支援的 Python 版本 {#use-a-supported-python-version}

請使用 Python 3.11 或更高版本。Python 3.10 及更早版本不再獲得安全修復：
3.10 已於 2026 年 10 月終止支援
（[Python 版本狀態](https://devguide.python.org/versions/)）。

## 依賴項如何檢查 {#how-dependencies-are-checked}

| 內容 | 在目前 `main` 分支上的做法 |
|---|---|
| Python 依賴項 | 列在 `requirements.txt` 中，使用最低版本（`>=`），而不是精確固定。每個安全下限都會註明它所規避的安全公告。全新安裝會得到最新的匹配版本。 |
| 開發工具 | 列在 `requirements-dev.txt` 中，測試和 lint 工具使用精確固定（`==`），它們的依賴項使用最低版本。 |
| 網站 | 鎖定在 `website/package-lock.json` 中。 |
| CI 中的依賴項檢查 | CI 工作流執行 `pip-audit -r requirements.txt`，發現問題就失敗。它也執行 Bandit 和 `npm audit`，但它們的發現不會導致失敗。 |
| 定時掃描 | 另一個工作流在推送到 `main` 和 `develop`、指向 `main` 的提取要求以及每週（週日 02:00 UTC）時執行。它執行 Bandit、Safety、pip-audit、`npm audit` 和 detect-secrets。發現的問題會被報告，但不會讓該工作流失敗。 |
| 軟體物料清單 | 文件建置會為 Python 和網站的依賴項生成 SBOM 檔案。 |

未針對 GitHub Actions Runner 驗證：CI、定時和文件工作流的行為；此表讀自工作流檔案。

要檢查你自己的安裝：

```bash
pip install pip-audit
pip-audit -r requirements.txt
```

範本功能沒有增加新的依賴項。它使用 PyYAML、openpyxl 和 python-docx，這些都是 InvenTag 本來就需要的。

## 出問題時減小影響 {#reduce-the-impact-if-something-goes-wrong}

InvenTag 會讀取你的 AWS 帳戶，所以你給它的憑證比工具本身更重要。

- **唯讀，最小權限。** 只給 InvenTag 讀取權限：[設定唯讀存取](../guides/read-only-access.md)。
- **短期憑證。** 使用 IAM Identity Center 或被擔任的角色，而不是放在磁碟上或 CI 機密中的存取金鑰。
  在 GitHub Actions 中使用 OIDC。
- **保持日誌私有。** 日誌中的機密會被遮蔽，但日誌仍然會描述你的帳戶。
- **固定你執行的版本。** 檢出 InvenTag 的發佈標籤，並把 GitHub Actions 固定到提交 SHA。

## 供應鏈事件之後 {#after-a-supply-chain-incident}

如果某個依賴項、某個 CI action，或者執行 InvenTag 的機器可能已被入侵：

1. **吊銷並輪換** InvenTag 使用過的憑證：刪除存取金鑰，吊銷活動的角色會話，並退出 SSO 會話。
2. **檢查 AWS CloudTrail**，檢視該身份發出的、InvenTag 不會發出的呼叫，
   尤其是任何不是 `List`、`Describe` 或 `Get` 的呼叫。
3. **檢查 IAM 策略是否仍然唯讀**，並移除任何多餘的權限。
4. **重建環境**，使用乾淨的虛擬環境：`pip install -r requirements.txt`，然後執行 `pip-audit`。
5. **把舊報告視為敏感資訊。** 它們列出了你的資源和標籤。

## 範本是資料，不是程式碼 {#templates-are-data-not-code}

範本用安全的 YAML 載入器讀取，不能執行程式碼或獲取 URL，只能引用它們自己資料夾內的檔案，
也不能包含存取金鑰。詳情：[範本](../templates/index.md#safe-by-design)。
