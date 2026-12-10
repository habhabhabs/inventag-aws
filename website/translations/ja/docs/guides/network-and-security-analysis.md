---
title: ネットワーク分析とセキュリティ分析
description: InvenTag のネットワーク分析とセキュリティグループ分析のフラグが Excel レポートに追加するもの、含まないもの、そして VPC とセキュリティグループのレビュー方法。
sidebar_position: 5
slug: /architecture/network-analysis
---

# ネットワーク分析とセキュリティ分析

**対象読者：** InvenTag で VPC、サブネット、セキュリティグループをレビューしたい人。

**このページでわかること：** 分析のフラグがレポートに何を追加するか。

## フラグが追加するもの {#what-the-flags-add}

InvenTag にはこのためのフラグが 2 つあります。

- `--enable-network-analysis`：VPC、サブネット、その使用状況。
- `--enable-security-analysis`：セキュリティグループ。

各フラグは Excel レポートにシートを 1 つ追加します。

- `--enable-network-analysis` は `Network Analysis` シートを追加します。各 VPC について、CIDR ブロック、IP アドレスの総数と空き数、使用率、サブネット数を載せ、その後にサブネットの表が続きます。
- `--enable-security-analysis` は `Security Analysis` シートを追加します。各セキュリティグループについて、ルールの数、リスクレベル、許可範囲の広いルールがあるかどうかを載せ、その後に各ルールの表が続きます。

制限：

- シートが書き出されるのは、スキャンで VPC やセキュリティグループが見つかった場合だけです。
- Word レポートにはネットワークやセキュリティのセクションはありません。
- ネットワーク ACL は Security Analysis シートには含まれません。`VPC` シートに表示されます。
- `--template` を使うと、フラグは **シートを追加しません**。組み込みのレポートテンプレートにはそのようなシートがないためです（`--template standard-bom` で確認しました）。既定のレイアウトか、`network_analysis` と `security_analysis` のセクションを保持するレイアウトファイル（`--excel-template`）を使ってください。
- リスクレベルは InvenTag の単純なルールによるもので、セキュリティ評価ではありません。

```bash
inventag --create-excel --enable-network-analysis --enable-security-analysis
```

モックした AWS に対するオフライン実行で、実行時の表示と各シートの最初の行（サンプルデータ）：

```text title="Output"
inventag.core.cloud_bom_generator.CloudBOMGenerator - WARNING - Cost Explorer: up to 1 request(s) in this run (billing validation: 1; cost trend: 0). AWS charges for each.
Performing network analysis...
Network analysis completed for 7 VPC resources
Performing security analysis...
Security analysis completed for 1 security groups
Data exported to bom_output/multi_account_bom_20261112_090000.xlsx
```

**シート：** `Summary`、`ATHENA`、`DYNAMODB`、`EC2`、`EVENTS`、`IAM`、`KMS`、`LAMBDA`、`S3`、`VPC`、`Network Analysis`、`Security Analysis`

`Network Analysis` シートの最初の行：

| VPC ID | VPC Name | CIDR Block | Total IPs | Available IPs | Utilization % | Subnet Count | Associated Resources |
|---|---|---|---|---|---|---|---|
| vpc-b790a8316b5a9b85e | vpc-b790a8316b5a9b85e | 172.31.0.0/16 | 65531 | 24545 | 0.0% | 6 | 1 |

**シート：** `Summary`、`ATHENA`、`DYNAMODB`、`EC2`、`EVENTS`、`IAM`、`KMS`、`LAMBDA`、`S3`、`VPC`、`Network Analysis`、`Security Analysis`

`Security Analysis` シートの最初の行：

| Security Group ID | Group Name | VPC ID | Risk Level | Inbound Rules | Outbound Rules | Associated Resources | Has Permissive Rules | Permissive Rule Details |
|---|---|---|---|---|---|---|---|---|
| sg-46eeda8dc8fa7955d | default | vpc-b790a8316b5a9b85e | low | 0 | 1 | 1 | No |  |

### ネットワーク分析が行うこと {#what-the-network-analysis-does}

- サブネットがパブリックとみなされるのは、そのサブネットが使うルートテーブル（自身のもの、または VPC のメインテーブル）に、すべてのアドレスを対象とするインターネットゲートウェイ（`igw-`）への有効なルートがある場合です。すべてのアドレスとは、`0.0.0.0/0` か `::/0`、または 2 つの半分 `0.0.0.0/1` と `128.0.0.0/1`（`::/1` と `8000::/1`）です。インターネットゲートウェイがあってもそのようなルートがない VPC では、サブネットはパブリックになりません。シートにはこの属性は表示されません。
- `Total IPs` は VPC の CIDR ブロックから求めます。`Available IPs` と `Utilization %` はサブネットから求めるため、3 つの列の数値は合計が合わず、サブネットのない VPC は空きが 0 と表示されます。IPv6 アドレスは数えません。
- `Associated Resources` は、API のデータが VPC やサブネットを示しているリソースを数えます：EC2 インスタンス、VPC 内の Lambda 関数、RDS の DB インスタンスとクラスター（たとえば Aurora）、ElastiCache クラスター（サブネットグループ経由）、MSK クラスター（ブローカーのサブネット）、EKS クラスター（`eks:DescribeCluster` が返すサブネット。クラスターごとに 1 回の呼び出し）。ロードバランサーや Lambda 関数のように複数のサブネットにあるリソースは、それぞれのサブネットで 1 回ずつ数えます。セキュリティグループ、ネットワーク ACL、ルートテーブル、ゲートウェイは VPC 自体を構成する要素であり、数えません。DB サブネットグループは設定であり、数えません。EFS ファイルシステムは数えません（マウントターゲットの取得には `elasticfilesystem:DescribeMountTargets` が必要ですが、読み取り専用ポリシーではこれが付与されません）。複数のアカウントのレポートでは、各アカウントをそれぞれの認証情報で分析します。ElastiCache クラスターを数えるために、InvenTag は `elasticache:DescribeCacheSubnetGroups` を読み取ります。この呼び出しが何らかの理由で失敗した場合は、警告 1 つと実行メモでそのことが示され、そのリージョンのクラスターは数えられず、シートの残りは通常どおり書き出されます。クラスターが数えられるのは、自身のアカウントのサブネットグループを通じた場合だけです。
- リソースの行のサブネットの列には、最初のサブネットだけが示されます。`Network Analysis` シートの `Associated Resources` 列は、そのリソースを各サブネットで数えます。
- 読み取るのは、スキャンするリージョンの VPC とサブネットだけです。ネットワーク ACL、セキュリティグループ、`MapPublicIpOnLaunch`、Direct Connect、VPN 接続、Network Firewall、ピアリングのルートはチェックしません。

### セキュリティ分析が行うこと {#what-the-security-analysis-does}

- 各ルールには、そのルールだけからリスクレベルが付けられます。`0.0.0.0/0` または `::/0` に開いているルールは、すべてのプロトコル、すべてのポート、または 22、23、3389、1433、3306、5432 を含む範囲を許可する場合は **critical** です。たとえば、ポート 20 から 25 は critical です。範囲に 1024 未満のポートがある場合は **high**、それ以外のポートは **medium** です。インターネットに開いた ICMP のルールは medium です。`/16` より広い送信元の範囲は medium なので、`10.0.0.0/8` は medium です。それ以外はすべて low です。
- アウトバウンドのルールは常に **low** です。アウトバウンドのトラフィックを開いておくのは AWS の既定です。
- グループのリスクレベルは、そのルールの中で最も高いレベルです。
- グループが未使用とみなされるのは、どのネットワークインターフェイスもそのグループを使っておらず、ほかのグループからも参照されておらず、`default` グループでもない場合です。起動テンプレートや Auto Scaling グループからしか参照されていないグループは、未使用に見えます。ネットワークインターフェイスを読み取れない場合、未使用とされるグループはありません。シートにはこの属性は表示されません。
- `Has Permissive Rules` 列は、インバウンドのルールが `0.0.0.0/0` または `::/0` に開いている場合に `Yes` になります。別のセキュリティグループやプレフィックスリストを参照するルールは一覧に載りますが、InvenTag はその参照の先を確認しません。ネットワーク ACL は分析しません。

### リスクのあるルールでパイプラインを失敗させる {#fail-a-pipeline-on-risky-rules}

`--risk-threshold LOW|MEDIUM|HIGH|CRITICAL` には `--enable-security-analysis` が必要です。InvenTag は、インバウンドとアウトバウンドのうち、`0.0.0.0/0` または `::/0` に開いているセキュリティグループのルールを確認します。いずれかのレベルがしきい値以上であれば、InvenTag はレポートを書き出し、各ルールをログに出して、終了コード 4 で終了します。

```text
2 security group rule(s) at or above risk level LOW:
  - sg-57691d920ce0e0a5e: outbound All All 0.0.0.0/0 (low)
```

アウトバウンドのルールは low なので、`--risk-threshold LOW` では、ほぼすべての VPC の `default` グループについて終了コード 4 になります。`MEDIUM` 以上ではアウトバウンドのルールは無視されます。数えるのはセキュリティグループのルールだけで、ネットワーク ACL やほかのリソースで終了コード 4 になることはありません。終了コード 5（`--fail-on-account-error`）と 6（`--fail-if-empty`）は 4 より優先されます。

### 権限 {#permissions}

どちらの分析も、スキャンする各リージョンで読み取り専用の EC2 呼び出しを行います。VPC、サブネット、セキュリティグループのための通常の `ec2:Describe*` 呼び出しに加え、`ec2:DescribeRouteTables`（パブリックサブネット）と `ec2:DescribeNetworkInterfaces`（未使用のグループ）が必要です。リポジトリのポリシーファイルにはこれらが含まれています。[IAM 権限](../reference/iam-permissions.md)を参照してください。これらがない場合、分析は続行し、その詳細を省きます。

## ネットワークリソースの詳細 {#more-detail-on-network-resources}

ネットワークリソースは、通常のすべてのスキャンに含まれます。`standard-bom` テンプレートでは、**VPC** シートに、VPC、サブネット、ルートテーブル、ネットワーク ACL、セキュリティグループが、それぞれのタグとともに表示されます。

設定も確認するには、AWS API が返したすべてのフィールドを追加します。

```yaml
# .inventag/templates/network-review.yaml
format_version: 1
kind: report
name: network-review
description: Every field, for a network review
extends: standard-bom
spec:
  title: Network review
  excel:
    include_all_fields: true
```

```bash
inventag --template network-review --create-excel --account-regions us-east-1
```

すると、VPC シートには AWS API が返したフィールドごとに列ができます。詳細ではありますが、要約はされていません。オフライン実行の例（サンプルデータ）：

VPC シートには 57 列あります。このサンプルの `raw_data.*` 列は次のとおりです。

```text
raw_data.AssignIpv6AddressOnCreation, raw_data.Associations, raw_data.AvailabilityZone, raw_data.AvailabilityZoneId, raw_data.AvailableIpAddressCount, raw_data.CidrBlock, raw_data.CidrBlockAssociationSet, raw_data.DefaultForAz, raw_data.Description, raw_data.DhcpOptionsId, raw_data.Entries, raw_data.GroupId, raw_data.GroupName, raw_data.InstanceTenancy, raw_data.IpPermissions, raw_data.IpPermissionsEgress, raw_data.Ipv6CidrBlockAssociationSet, raw_data.Ipv6Native, raw_data.IsDefault, raw_data.MapPublicIpOnLaunch, raw_data.NetworkAclId, raw_data.OwnerId, raw_data.PrivateDnsNameOptionsOnLaunch.EnableResourceNameDnsAAAARecord, raw_data.PrivateDnsNameOptionsOnLaunch.EnableResourceNameDnsARecord, raw_data.PrivateDnsNameOptionsOnLaunch.HostnameType, raw_data.Routes, raw_data.RouteTableId, raw_data.SecurityGroupArn, raw_data.State, raw_data.SubnetArn, raw_data.SubnetId, raw_data.Tags, raw_data.VpcId
```

## 次のステップ {#next-steps}

- [機能の状況](../getting-started/status.md)
- [テンプレートを調整する](../templates/adapt-a-template.md)
