<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
  <img src=".github/assets/banner-light.svg" width="100%" alt="leeskills：散らばったインターフェースの断片がレビューフレームを通り、整った一覧になるイラスト">
</picture>

<h3>画面の文言やデザイン、動きから実際の操作結果まで<br>根拠に基づいてレビューする Agent Skills</h3>

<a href="https://github.com/fromiron/leeskills/actions/workflows/validate.yml"><img alt="検証ステータス" src="https://github.com/fromiron/leeskills/actions/workflows/validate.yml/badge.svg"></a>
<a href="https://github.com/fromiron/leeskills/releases/tag/v0.11.0"><img alt="バージョン 0.11.0" src="https://img.shields.io/badge/version-0.11.0-007FA8?style=flat-square"></a>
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

オープンな [`skills` CLI](https://skills.sh/docs/cli) がこの GitHub リポジトリを
取得し、`skills/` 内のパッケージをインストールします。npm への公開はありません。
インストール後は、普段の言葉で依頼できます。

```text
このランディングページを design-workflow で見直してください。根拠のないコピーや、
主なタスクに役立たないデザインを探し、製品らしい言葉、必要な操作、
アクセシビリティは残してください。確認したことと推測を分け、必要な範囲だけ
直した後で、主な操作をもう一度確認してください。
```

確認したいことが決まっていれば、個別スキルを直接指定できます。たとえば
「`review-motion` で2つのメニューが開く速さをそろえてください。プレビューは
移動距離が長いので、今の表示時間を保ってください」と依頼できます。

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
> 残し、旧名と新名が両方登録されないようにする手順です。

## 実際の出力

以下のスクリーンショットはすべて、[`examples/`](examples/README.md) のサンプル
データを同梱スクリプトで実際にレンダリングしたページです。作り込んだモックでは
ありません。

### トークン提案の進め方を選ぶ

デザイントークンを提案する前に、エージェントが一度だけ尋ねます。プロジェクトを
自分で分析するか、先にいくつか質問するか。質問は1つの質問バンクからプレーン
テキストで出力されるので、Claude Code、Codex など、どのクライアントでも同じ
質問になります。

```text
1. デザイントークンの提案をどう進めますか？
   A. AI自動提案：プロジェクトを分析して提案
   B. 質問で決める：先に短い質問4つに答える

あなた › B

1. 画面の主な色の系統はどれがよいですか？
   A. 青・紺
   B. 緑・青緑
   C. 暖色（赤・オレンジ）
   D. AIに任せる
   自由入力：ほかの色の系統、無彩色、または既存のブランドカラー
   （例：#0f766e、rgb(15, 118, 110)、oklch(51.1% 0.086 186.4)）
… 画面テーマ、書体のスタイル、角の質問が続きます …

あなた › 1 oklch(52% 0.17 255)  2C  3D  4B
```

### 1ページで確認できる提案書

<img src=".github/assets/showcase/token-proposal-cover-ja.png" width="100%" alt="トークン提案書「クリニック予約のトークン（例）」の表紙。提案書の青いブランドカラーの上に、角丸と余白の弧を描いた線、作成日、提案の方法、状態が並ぶ">

<sub>**ブランドカラーから始まります。** 表紙は提案書の最初のブランドカラーで塗ります。文字は、提案書の `primary-foreground` が 4.5:1 に届けばその色を、届かなければ白か墨色を使います。表紙の線画は提案書の角丸と余白のトークンから描きます。</sub>

<img src=".github/assets/showcase/token-proposal-themes-ja.png" width="100%" alt="カラーの役割のセクション。小さな予約カードをライトとダークのテーマで並べて描き、「primary」の段階が表示されている間は主要ボタンに輪郭線が付き、横にはその役割のライト・ダークのプリミティブが並ぶ">

<sub>**すべての役割をライトとダークで。** カラーの役割をスクロールすると、提案書の役割だけで塗った小さな画面の中で、いまの役割が使われている場所に両テーマとも輪郭線が付きます。すべての文字の組み合わせとフォーカスリングは、テーマごとにコントラストを確認します。</sub>

<img src=".github/assets/showcase/token-proposal-type-ja.png" width="100%" alt="system-ui の書体ポスター。プライマリ・ライト、ニュートラル・ライト、プライマリ・ダークの面ごとに大きな「Aa」、グリフ、見出しと本文の見本、ウェイト、配信方法、ライセンス、カラーランプに沿って12pxから48pxまで続くタイプスケールが並ぶ">

<sub>**ポスターのシリーズで見る書体。** 書体ごとに、提案書の面の上でグリフ、ウェイト、配信方法、ライセンスを示します。下のタイプスケールは実際のサイズを使い、実際のカラーランプの段階に沿って塗ります。</sub>

ページの最後には、ライトとダークを含むトークンが CSS カスタムプロパティと
デザイントークン JSON で並び、それぞれにコピーボタンがあります。同じページを
自分でレンダリングできます。

```bash
python skills/review-visuals/scripts/render_token_proposal.py examples/token-proposal-showcase.ja.json --output token-proposal.html
```

上の質問への回答がどのトークンに反映されたかを見るには、
`examples/token-proposal-guided.ja.json` をレンダリングしてください。

### 範囲をわきまえた検証

ボタンの文言を1つ変えたら、変更した範囲だけを検証します。変更部分は合格でき
ますが、それで製品全体をリリース可能とは判定しません。以下は同梱の検証スクリプト
がこのケースで出力した内容の一部です。

```json
{
  "verdict": "targeted-pass",
  "release_ready": false,
  "not_checked": ["deletion", "glance-hierarchy", "growth", "keyboard-focus", "primary-task", "provenance", "reduced-motion", "substitution"]
}
```

### ジャーニーをマップにして、何が確認済みかを見る

`map-flows` は、ユーザーが複数の画面を通ってゴールに着くまでを1つのマップで
管理します。マップは、設計したことと製品について分かっていることを分けて
記録します。実行記録が実際に行ったステップだけを確認済みと数えます。下の画面は、
同梱のフィクスチャアプリを実際のブラウザーでポインターとキーボードの両方で
たどった結果です。

<img src=".github/assets/showcase/flow-map-overview-ja.png" width="100%" alt="「Log a workout」のフローマップページの上部。実行記録4件、遷移19件中7件を実行で確認、確認したリビジョン flow-app-before、「実行で確認」「確認済み、未実行」「根拠なし」に分かれた根拠のバー、最初の項目「ゴールに到達できない」">

<sub>**どこまで分かっているかがひと目で分かります。** バーは、実行で確認したステップ、コードで見ただけのステップ、根拠のないステップを分けて示します。ほかのスキルが判断すべき項目には、そのスキルが書かれています。</sub>

<img src=".github/assets/showcase/flow-map-diagram-ja.png" width="100%" alt="状態カードで描いたフローマップと横の凡例。基本経路が先に並び、番号付きのステップの線の下に淡い帯が敷かれる。各行は操作で、遷移先、条件、「実行確認」「確認のみ」「根拠なし」「ブロック・キーボード」などの状態表示が付き、線の始点の×は一部の実行記録が通れなかったステップを示す">

<sub>**カードは状態、行は操作です。** 基本経路が先に並び、そのステップには番号と淡い帯が付きます。右側の線は下のカードへ、左側の線は上のカードへつながります。状態は色だけでなく、言葉と線の種類で示します。この例では、ポインターでは「Add set」に到達しましたがキーボードでは到達できず、線の始点に×が付いています。</sub>

同じページを自分で作ることも、2つのリビジョンを比べることもできます。

```bash
python skills/map-flows/scripts/render_flow.py evals/fixtures/flow-app/before/ux-flows/log-workout.flow.json --language ja --revision flow-app-before --output flow-map.html
python skills/map-flows/scripts/compare_flows.py evals/fixtures/flow-app/before/ux-flows/log-workout.flow.json evals/fixtures/flow-app/after/ux-flows/log-workout.flow.json
```

比較でリグレッションとして報告するのは、できていたことができなくなった場合
だけです。記録を破棄する前に確認が入って経路が長くなった、といった変化は、
判断が必要な変更として別に示します。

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

[メニューの例](evals/fixtures/motion-menus.html)では、どちらも8px移動しますが、
一方は `160ms ease-out`、もう一方は `320ms linear` で開きます。
[`review-motion`](skills/review-motion/SKILL.md) は2つのメニューに共通のトークンを
使い、48px移動するプレビューには長めの遷移時間を残すよう提案します。
修正後は通常時と「視差効果を減らす」設定時の両方で、開きかけのメニューを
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
| **`verify-action-recovery`**<br>応答の消失やキャンセルとの競合が起きた処理を1件追う | 画面の表示、サービス側の受け付け、最終的な反映結果を時系列で照合し、試行回数と確認できた反映件数を別々に集計します。 |
| **`review-visuals`**<br>視覚表現のルールとトークンを設計する | ビジュアルの基準、レスポンシブ・文字組み・入れ子の角丸のチェック、依頼があれば AI の分析または質問への回答から作る[トークン提案ページ](#実際の出力) |
| **`edit-copy`**<br>プロダクトのコピーを整える | 根拠があり、プロダクトの語り口と各言語に合うコピー |
| **`review-motion`**<br>動きのタイミングと演出を調整する | 役割に応じて速さ、イージング、表示順をそろえ、遷移中の入力と動きを抑える設定での挙動を個別に確認します。 |
| **`check-accessibility`**<br>アクセシビリティを基準ごとに確認する | 文書構造、キーボード、フォーカス、リフロー、コントラスト、状態の確認と、確認できなかった項目 |
| **`verify-changes`**<br>修正後の成果物を確かめる | 小さな変更には変更範囲の確認、リリース判断には削除後の影響・要素の増加・リフロー・出典・主要タスクの全確認 |

`verify-content` は何を言ってよいかを、`edit-copy` はどう言うかを決めます。
カードやグラデーション、モーションは、操作やアクセシビリティを損なわず、
タスクに役立つ場合やプロダクトの個性を表す場合に残します。

<details>
<summary><b>どのスキルが依頼に合いますか？</b></summary>

<br>

| 依頼の例 | 最初に使うスキル | 必要に応じて追加する確認 |
|---|---|---|
| この資料で新しいランディングページの構成を考えてください。 | `plan-structure` | 主張の出典が必要なら `verify-content` |
| この画面で気が散る原因を探してください。 | `audit-design` | アニメーションが操作を妨げていれば `review-motion` |
| 画面ごとに異なるメニューの開く速さをそろえてください。 | `review-motion` | 修正後に `verify-changes` で通常時と動きを抑えた場合を個別に確認します。 |
| 登録中にどこで行き詰まるか調べてください。 | `map-flows` | キーボードで先に進めなければ `check-accessibility` |
| 共通ダイアログの状態を定義してください。 | `review-components` | 新しい状態にカラートークンが必要なら `review-visuals` |
| ヘッダーとサイドバーで名前変更の結果を比べてください。 | `compare-action-outcomes` | 読み取り専用オプションの適用範囲が曖昧なら `review-components` |
| 応答がなく再送したら、2件登録されましたか？ | `verify-action-recovery` | 根拠が十分ならここで終了します。反映件数を確認できなければ不明と記します。 |
| このボタンの文言を短くしてください。 | `edit-copy` | 修正後に `verify-changes` で変更した文言を実際の画面で確認します。 |

</details>

## 返ってくるもの

| 依頼 | 結果 |
|---|---|
| **レビュー** | 指摘ごとの場所、根拠、最小限の修正案、確認方法。成果物のファイルは変更しません。 |
| **修正** | 実際の変更と最終確認、実施した検査、未確認の項目、元に戻す方法 |
| **小さな下書きの確認** | `audit-design` の quick pass。スコアやリリース判定なしで5件以内に絞った指摘と、省略した検査の一覧 |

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
| ![Measured](https://img.shields.io/badge/Measured-007FA8?style=flat-square) | 決定的なテストや計算で得た値 |
| ![Inferred](https://img.shields.io/badge/Inferred-B26A00?style=flat-square) | 根拠から判断できるが、直接は確認していないこと |
| ![Unknown](https://img.shields.io/badge/Unknown-6E7781?style=flat-square) | 提供された資料だけでは分からないこと |

確認できないことは、確認できないと書きます。ほかの依頼例やデータの例は
[`examples/`](examples/README.md) にあります。

## インストール方法

### Codex と Claude Code にグローバルでインストール・更新する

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
├── scripts/      # 任意の反復チェック
└── evals/        # トリガーと出力の評価ケース
```

- `SKILL.md` は、オープンな Agent Skills の frontmatter フィールドだけを使います。
- 判断の基準は Markdown にまとめています。必須フィールドやファイル構成のように
  繰り返し確認できる項目は、任意の Python 3.9+ スクリプトが検査します。
  標準ライブラリだけで動き、対話やネットワーク接続を必要としません。
- トリガーの評価ケースは英語、韓国語、日本語に対応し、似ていても起動すべきでない
  例も含みます。[evals/](evals/README.md) にはカタログ全体のルーティングケースと
  実行記録の形式があります。評価ケースの網羅範囲を確かめるもので、実際の
  クライアントでの起動率を測るものではなく、記録済みの実行はまだありません。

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
