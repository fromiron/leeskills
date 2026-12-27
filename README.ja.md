<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
  <img src=".github/assets/banner-light.svg" width="100%" alt="leeskills：散らばったインターフェースの断片がレビューフレームを通り、整った一覧になるイラスト">
</picture>

<h3>画面の文言やデザイン、動きから実際の操作結果まで<br>根拠に基づいてレビューする Agent Skills</h3>

<a href="https://github.com/fromiron/leeskills/actions/workflows/validate.yml"><img alt="検証ステータス" src="https://github.com/fromiron/leeskills/actions/workflows/validate.yml/badge.svg"></a>
<a href="https://github.com/fromiron/leeskills/releases/tag/v0.12.1"><img alt="バージョン 0.12.1" src="https://img.shields.io/badge/version-0.12.1-007FA8?style=flat-square"></a>
<img alt="オープンな Agent Skills 形式" src="https://img.shields.io/badge/format-Agent_Skills-111111?style=flat-square">
<a href="LICENSE"><img alt="MIT ライセンス" src="https://img.shields.io/badge/license-MIT-F4E9D8?style=flat-square"></a>

[English](README.md) · [한국어](README.ko.md) · **日本語**

[クイックスタート](#クイックスタート) · [実際の出力](#実際の出力) · [仕組み](#仕組み) · [スキル一覧](#スキル一覧) · [返ってくるもの](#返ってくるもの) · [インストール方法](#インストール方法) · [ドキュメント](#ドキュメント)

</div>

<br>

leeskills は、コーディングやデザインを行うエージェントに、英語・韓国語・日本語で
使える13個のレビュースキルを追加します。**`design-workflow`** に作業を依頼すると、
12個の個別スキルから必要なものだけを選びます。各スキルは単独でも使えます。

> [!NOTE]
> スキルが判断するのは、目の前にある成果物だけです。誰が作ったか、AI を使ったかは
> 推測せず、足りない部分を架空の顧客名、数値、引用、実績で埋めることもしません。

## クイックスタート

```bash
npx skills add fromiron/leeskills
```

[`skills` CLI](https://skills.sh/docs/cli) がこの GitHub リポジトリを
取得し、`skills/` 内のパッケージをインストールします。leeskills のスキルは npm で配布していません。
インストール後は、普段の言葉で依頼できます。

```text
このランディングページを design-workflow で見直してください。
ありきたりな文言や根拠のない主張、主なタスクに役立たないデザイン要素を
探してください。製品らしい語り口や必要な操作、アクセシビリティは維持してください。
確認した事実と推測を区別し、必要な箇所だけを修正してから、
主な操作の流れをもう一度確認してください。
```

確認したいことが決まっていれば、個別スキルを直接指定できます。たとえば
「`review-motion` で2つのメニューが開くまでの時間をそろえてください。プレビューパネルは移動距離が長いので、遷移時間は今のままにしてください」と依頼できます。

`--list` で一覧を確認し、`--skill` で1つだけインストールできます。

```bash
npx skills add fromiron/leeskills --list
npx skills add fromiron/leeskills --skill design-workflow
npx skills add fromiron/leeskills --skill review-motion
npx skills add fromiron/leeskills --skill compare-action-outcomes
npx skills add fromiron/leeskills --skill verify-action-recovery
```

カタログ全体をインストールすると、`design-workflow` から12個の個別スキルを
すべて利用できます。必要なスキルを呼び出すか、同じ親フォルダにあるパッケージを
読み込みます。`design-workflow` しか使えない場合、レビューの範囲は限られます。
不足しているスキルと省略した確認項目を示し、スコアや判定、トークンの提案ページは
出力しません。

> [!TIP]
> `anti-ai-slop` などの旧名称でインストールしている場合は、
> [名称の移行手順](docs/skill-name-migration.md)に従ってください。ローカルの変更を
> 残し、新旧のスキルが重複して登録されるのを防ぎます。

## 実際の出力

以下は同梱スクリプトで生成したページのスクリーンショットです。
トークン提案書には[サンプルデータ](examples/README.md)を、フローマップには[サンプルアプリのマップと実行記録](evals/fixtures/flow-app/before/ux-flows/)を使っています。

### トークン提案の進め方を選ぶ

提案の進め方を指定していない場合、エージェントはプロジェクトの分析だけで提案するか、質問への回答も反映するかを尋ねます。
Claude Code や Codex などで共通の質問リストを使えます。

```text
1. デザイントークンの提案をどう進めますか？
   A. AIにプロジェクトの分析と提案を任せる
   B. 先に基本の質問に答える（最大4問）

あなた › B

1. アクセントカラーにはどの系統の色を使いますか？
   A. 青・紺
   B. 緑・青緑
   C. 暖色（赤・オレンジ）
   D. AIに任せる
   自由入力：ほかの色の系統、無彩色、または既存のブランドカラー
   （例：#0f766e、rgb(15, 118, 110)、oklch(51.1% 0.086 186.4)）
… 画面のテーマ、書体のスタイル、角の丸みについての質問が続きます …

あなた › 1 oklch(52% 0.17 255)  2C  3D  4B
```

### 1ページで確認できる提案書

<img src=".github/assets/showcase/token-proposal-cover-ja.png" width="100%" alt="「クリニック予約のデザイントークン（例）」の表紙。青い背景に角の丸みと余白を線と円弧で示しています。サンプルデータを使った AI の自動提案で、まだ導入されていません。">

<sub>**最初のブランドカラーを表紙の背景に使います。** `primary-foreground` と背景色のコントラスト比が 4.5:1 以上なら、この色を文字に使います。基準を満たさない場合は、白か黒に近い色を選びます。線画には角の丸みと余白のトークンを使います。</sub>

<img src=".github/assets/showcase/token-proposal-themes-ja.png" width="100%" alt="ライトテーマとダークテーマの予約カードが並び、「primary」に対応する「予約する」ボタンが枠で囲まれています。右側には各テーマの色を示す blue-700 と blue-300 が表示されています。">

<sub>**色の使い方を両テーマで比較できます。** 色の役割を一覧で確認しながらスクロールすると、ライトとダークの両方のプレビューで、該当する色を使った箇所が枠で囲まれます。各テーマで、指定した文字色と背景色の組み合わせとフォーカスリングのコントラストを確認します。</sub>

<img src=".github/assets/showcase/token-proposal-type-ja.png" width="100%" alt="背景色の異なる3枚の system-ui ポスター。グリフ、見出しと本文の見本、ウェイト、配信方法、ライセンス情報、12pxから48pxまでの文字サイズの見本が並びます。">

<sub>**ポスターのシリーズで見る書体。** 各ポスターでは、提案した背景色にグリフとウェイトの見本を表示し、書体の配信方法とライセンスを示します。下部では文字を提案どおりのサイズで表示し、段階ごとに背景色を変えています。</sub>

ページの最後で、両テーマのトークンを CSS カスタムプロパティまたはデザイントークン JSON としてコピーできます。
形式ごとにコピーボタンがあります。次のコマンドで同じページをレンダリングできます。

```bash
python skills/review-visuals/scripts/render_token_proposal.py examples/token-proposal-showcase.ja.json --output token-proposal.html
```

上の質問への回答がどのトークンに反映されたかを見るには、
`examples/token-proposal-guided.ja.json` をレンダリングしてください。

### 変更の影響範囲に絞った検証

ボタンの文言を1つ変えた場合は、その影響が及ぶ範囲だけを検証します。
この検証に合格しても、製品全体をリリースできるとは限りません。
以下は同梱の検証スクリプトの出力例です。

```json
{
  "verdict": "targeted-pass",
  "release_ready": false,
  "not_checked": ["deletion", "glance-hierarchy", "growth", "keyboard-focus", "primary-task", "provenance", "reduced-motion", "substitution"]
}
```

### フローマップで検証済みのステップを確認する

`map-flows` は、ユーザーが複数の画面を経て目的を達成するまでの流れを1つのマップにまとめます。
マップでは設計上の経路と製品で確認できた経路を区別します。
条件ごとの最新の実行結果のうち、少なくとも1つで想定した状態に到達していれば、そのステップを検証済みとします。
以下は、ブラウザーでサンプルアプリをポインターとキーボードで操作した結果です。

<img src=".github/assets/showcase/flow-map-overview-ja.png" width="100%" alt="「Log a workout」の概要。flow-app-before の実行記録4件で遷移19件中7件を検証済み。最初の2項目は「ゴールに到達できない」と「失敗後に復旧できない」です。">

<sub>**検証範囲がひと目で分かります。** 棒グラフでは、実際に操作して確認したステップ、資料で確認したステップ、根拠のないステップを区別しています。追加の確認が必要な項目には、担当するスキル名を表示します。</sub>

<img src=".github/assets/showcase/flow-map-diagram-ja.png" width="100%" alt="フローマップの最初の4枚のカードと凡例。「実行確認」「資料で確認」「根拠なし」「ブロック・キーボード」などの表示があります。線の始点の×は、一部の条件でのみ想定した状態に到達したステップを示します。">

<sub>**カードは状態、行は操作です。** 基本経路が先に並び、そのステップには番号と淡い帯が付きます。右側の線は下のカードへ、左側の線は上のカードへつながります。状態は色だけでなく、言葉と線の種類で示します。この例では「Add set」をポインターで選択できましたが、キーボードではフォーカスを移せませんでした。そのため、線の始点に×が付いています。</sub>

同じページを自分で作ることも、2つのリビジョンを比べることもできます。

```bash
python skills/map-flows/scripts/render_flow.py evals/fixtures/flow-app/before/ux-flows/log-workout.flow.json --language ja --revision flow-app-before --output flow-map.html
python skills/map-flows/scripts/compare_flows.py evals/fixtures/flow-app/before/ux-flows/log-workout.flow.json evals/fixtures/flow-app/after/ux-flows/log-workout.flow.json
```

以前は正常に動作していた操作や経路で失敗するようになった場合のみ、リグレッションとして報告します。
運動記録を破棄する前に確認の手順が加わって経路が長くなった場合など、判断が必要な変更は別に示します。

## 仕組み

`design-workflow` は依頼に合った確認から始めます。調べた結果、依頼の範囲内で
新たな疑問が生じたときだけ、必要な確認を追加します。図は選べるスキルを
テーマ別にまとめたものです。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/workflow-ja-dark.svg">
  <img src=".github/assets/workflow-ja-light.svg" width="100%" alt="design-workflow が依頼に合うスキルを選び、範囲内で新たな疑問が出たときだけ確認を追加します。同じ操作の結果を入口ごとに比べるには compare-action-outcomes、障害時に1件の処理の復旧を追うには verify-action-recovery を使えます。同じ条件で有効な根拠を再利用し、修正後は影響を受けた動作を再確認します。">
</picture>

バージョンと条件が同じなら、有効な根拠を再利用します。レビューのみの場合は
ファイルを変更しません。依頼に応じて修正した後は、影響を受けた動作を再確認し、
実施できなかった検査を報告します。

### 画面に見えるメモは1件。実際に保存されたのは何件でしょうか？

[保存の例](evals/fixtures/actions/paired-save.md)では、ヘッダーとドロワーから
同じフォームを開けます。どちらの経路でも画面には新しいメモが1件表示されます。

1. [`compare-action-outcomes`](skills/compare-action-outcomes/SKILL.md) で両方の経路を比べると、ドロワーでのみタイムアウトが発生し、再試行ボタンが表示されます。
2. [`verify-action-recovery`](skills/verify-action-recovery/SKILL.md) でドロワーからの保存記録を追うと、タイムアウトの前に1件、再試行でもう1件作成されています。この場合、再送を促す前に最初のリクエストの処理結果を照会する必要があります。

### どのアニメーションのタイミングをそろえるべきでしょうか？

[メニューの例](evals/fixtures/motion-menus.html)では、2つのメニューがどちらも8px移動しますが、
一方は `160ms ease-out`、もう一方は `320ms linear` で開きます。
[`review-motion`](skills/review-motion/SKILL.md) は2つのメニューに共通のトークンを
使い、48px移動するプレビューには長めの遷移時間を残すよう提案します。
修正後は通常時と、動きを抑える設定を有効にした場合の両方で、開きかけのメニューを
閉じてから再び開き、最終状態とキーボードフォーカスを確認します。

## スキル一覧

| スキル | 得られるもの |
|---|---|
| **`design-workflow`**<br>作業をまとめて依頼する | 必要な個別スキルを選び、ひとつにまとめた結果 |
| **`audit-design`**<br>既存の成果物を診断する | 確認できた問題と整理の順番。依頼があればリスクスコアも |
| **`verify-content`**<br>出典が裏付ける主張を確かめる | 出典付きのコンテンツ一覧と、空いたままの項目 |
| **`plan-structure`**<br>コンテンツの順序とナビゲーションを決める | タスクを基準に選んだ構造と、不採用にした案 |
| **`map-flows`**<br>画面をまたぐジャーニーをマップにする | 設計と製品の根拠を分けたフローマップ、経路・復旧・行き止まり・リグレッションの分析、依頼があれば[レンダリングしたマップ](#実際の出力) |
| **`review-components`**<br>再利用する UI の仕様をそろえる | 構造、状態、動作、アクセシビリティ、担当範囲、デザインとコードの差分 |
| **`compare-action-outcomes`**<br>同じ操作の結果を実際の呼び出し箇所ごとに比べる | 条件をそろえて比較した結果。読み取り専用モードなど、明示された機能の範囲で説明できる差だけを除外します。 |
| **`verify-action-recovery`**<br>応答が届かなかったり、キャンセルと処理が重なったりした操作を1件追跡する | 画面の表示、サービス側の受け付け、最終的な反映結果を時系列で照合し、試行回数と確認できた反映件数を別々に集計します。 |
| **`review-visuals`**<br>視覚表現のルールとトークンを設計する | ビジュアルの基準、レスポンシブ・文字組み・入れ子の角丸のチェック、依頼があれば AI の分析または質問への回答から作る[トークン提案ページ](#実際の出力) |
| **`edit-copy`**<br>プロダクトのコピーを整える | 根拠があり、プロダクトの語り口と各言語に合うコピー |
| **`review-motion`**<br>動きのタイミングと演出を調整する | 役割に応じて速さ、イージング、表示順をそろえ、遷移中に操作したときの挙動と、動きを抑える設定での挙動をそれぞれ確認します。 |
| **`check-accessibility`**<br>アクセシビリティを基準ごとに確認する | 文書構造、キーボード操作、フォーカス、リフロー、コントラスト、ステータスメッセージの検査結果と未確認の項目 |
| **`verify-changes`**<br>修正後の成果物を確かめる | 小さな変更では影響範囲に絞って検証します。リリースの可否を判断するときは、削除の影響、コンテンツの増加、リフロー、出典、主要タスクなど、必須項目をすべて確認します。 |

`verify-content` はどの主張に裏付けがあるかを確認し、`edit-copy` はその内容をどう表現するかを決めます。
カードやグラデーション、モーションは、操作やアクセシビリティを損なわず、
タスクに役立つ場合やプロダクトの個性を表す場合に残します。

<details>
<summary><b>どのスキルが依頼に合いますか？</b></summary>

<br>

| 依頼の例 | 最初に使うスキル | 必要に応じて追加する確認 |
|---|---|---|
| この資料で新しいランディングページの構成を考えてください。 | `plan-structure` | 主張の出典が必要なら `verify-content` |
| この画面で気が散る原因を探してください。 | `audit-design` | アニメーションが操作を妨げていれば `review-motion` |
| 同じメニューがどの画面でも同じ速さで開くようにしてください。 | `review-motion` | 修正後に `verify-changes` で通常時と動きを抑えた場合を個別に確認します。 |
| 登録中にどこで行き詰まるか調べてください。 | `map-flows` | キーボードで先に進めなければ `check-accessibility` |
| 共通ダイアログの状態を定義してください。 | `review-components` | 新しい状態にカラートークンが必要なら `review-visuals` |
| ヘッダーとサイドバーで名前変更の結果を比べてください。 | `compare-action-outcomes` | 読み取り専用オプションの適用範囲が曖昧なら `review-components` |
| 応答がなかったので再送しました。二重に登録されていないか確認してください。 | `verify-action-recovery` | 根拠が十分ならここで終了します。反映件数を確認できなければ不明と記します。 |
| このボタンの文言を短くしてください。 | `edit-copy` | 修正後に `verify-changes` で変更した文言を実際の画面で確認します。 |

</details>

## 返ってくるもの

| 依頼 | 結果 |
|---|---|
| **レビュー** | 指摘ごとの場所、根拠、最小限の修正案、確認方法。成果物のファイルは変更しません。 |
| **修正** | 実際の変更と最終確認、実施した検査、未確認の項目、元に戻す方法 |
| **小規模な草案の簡易レビュー** | `audit-design` の quick pass。スコアやリリース判定なしで5件以内に絞った指摘と、省略した検査の一覧 |

指摘は次のような形式で返ります。以下は形式を示すための例で、実際の製品を
レビューした結果ではありません。

```text
Observed · ヒーローの見出し · src/pages/index.html:14
  根拠    「業務効率を最大化」に対応する事実がコンテンツ一覧にありません。
  修正    対応しているエクスポート形式など、提供された事実に置き換えます。
  確認    verify-content を再実行し、見出しが出典と結び付くことを確かめます。
```

主な指摘には、次のいずれかのラベルを付けます。

| ラベル | 意味 |
|---|---|
| ![Observed](https://img.shields.io/badge/Observed-2E7D32?style=flat-square) | 提供されたコピー、画面、マークアップ、コード、デザインファイル、トークンから直接確認したこと |
| ![Measured](https://img.shields.io/badge/Measured-007FA8?style=flat-square) | 成果物やその表示結果をもとに、実測または計算して得た値 |
| ![Inferred](https://img.shields.io/badge/Inferred-B26A00?style=flat-square) | 根拠から判断できるが、直接は確認していないこと |
| ![Unknown](https://img.shields.io/badge/Unknown-6E7781?style=flat-square) | 提供された資料だけでは分からないこと |

確認できなかった項目には「Unknown」と明記します。ほかの依頼例やデータの例は
[`examples/`](examples/README.md) にあります。

## インストール方法

### Codex と Claude Code で使うスキルのグローバルインストールと更新

全プロジェクトで13個のスキルを使うには、以下のコマンドでインストールして
一覧を確認します。片方のクライアントだけで使う場合は、`--agent` の後に
その名前だけを残します。更新するときは、[ローカルの変更をバックアップ](docs/skill-name-migration.md)
してから同じコマンドを実行します。

```bash
npx skills add fromiron/leeskills --global --agent codex claude-code --skill '*'
npx skills list --global
```

<details>
<summary><b>クライアント別のアダプター</b></summary>

<br>

クライアントごとの説明は、[Codex](adapters/codex/README.md)、
[Claude Code](adapters/claude-code/README.md)、
[汎用](adapters/generic/README.md)の各アダプターにあります。スキルの自動検出に
対応していないクライアントは、[手動で組み込む例](examples/manual-agent-integration.md)
を参照してください。

</details>

<details>
<summary><b>クローンからインストール</b></summary>

<br>

クローンからインストールする場合や、場所を指定する場合は、同梱のインストーラーを
使います。実際に書き込むには `--dry-run` を外してください。`--force` を指定しない
限り、既存のスキルは上書きしません。

```bash
python scripts/install.py --client codex --scope repo --mode copy --dry-run
python scripts/install.py --client claude-code --scope repo --mode copy --dry-run
python scripts/install.py --client generic --target /path/to/skills --mode copy --dry-run
```

</details>

## ディレクトリ構成

<details>
<summary><b>各スキルの中身</b></summary>

<br>

```text
skill-name/
├── SKILL.md      # スキルの手順
├── references/   # 必要なときに読む資料
├── assets/       # スキーマとテンプレート
├── scripts/      # 必要に応じて実行するチェックスクリプト
└── evals/        # トリガーと出力の評価ケース
```

- `SKILL.md` は、オープンな Agent Skills の frontmatter フィールドだけを使います。
- 判断基準は Markdown にまとめています。
  必要に応じて、同梱のスクリプトを Python 3.9 以上で実行し、必須フィールドやファイル構成を検査できます。
  スクリプトは標準ライブラリだけで動作し、対話入力やネットワーク接続は不要です。
- トリガーの評価ケースは英語、韓国語、日本語に対応し、似ていても起動すべきでない
  例も含みます。[evals/](evals/README.md) にはカタログ全体のルーティングケースと
  実行記録の形式があります。
  リポジトリの検証では、必要な評価ケースがそろっているかを確認します。
  実際のクライアントでのスキルの起動率は測定しません。クライアントを使った評価はまだ記録されていません。

</details>

## 開発

```bash
make check
```

`python scripts/validate_repo.py` と `python -m unittest discover -s tests -v` を
実行します。`make` がない場合は、この2つを直接実行してください。利用できる
Python 3.9+ のランチャーに合わせて `python3` や `py -3` も使えます。CI は Ubuntu と
Windows で、Python 3.9 と 3.12 を使って同じチェックを実行します。スキルを追加する
前に [CONTRIBUTING.md](CONTRIBUTING.md) を確認してください。

## ドキュメント

| ドキュメント | 内容 |
|---|---|
| [アーキテクチャ](docs/architecture.md) | 構成、データ契約、移植できる範囲 |
| [連携方法](docs/integration.md) | クライアントの設定と呼び出し方 |
| [名称の移行](docs/skill-name-migration.md) | 新旧名称の対応と既存インストールの更新 |
| [評価](docs/evaluation.md) | 起動率の測定、出力の比較、リリース基準 |
| [デザインの基礎](docs/design-foundations.md) | スキルが参照するプロダクトとデザインの原則 |
| [出典ノート](docs/source-notes.md) | 出典と外部ガイドラインの扱い |
| [変更履歴](CHANGELOG.md) | リリースの履歴 |

## ライセンス

[MIT](LICENSE)
