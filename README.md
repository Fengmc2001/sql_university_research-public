# 空欄は0点と同じ？

日本語 · [English](README.en.md) · [成績表を試す](https://fengmc2001.github.io/sql_university_research-public/) · [集計に使う SQL](query.sql)

大学と専攻で絞り込める検索ツールを作ったとき、読み込めない得点も空欄も、集計前に0で埋めていました。すると数学を受けて0点だった人と、得点の記録がない人を後から区別できません。

この例では、架空の12人に2回分の得点を用意し、同じ表を2通りの方法で集計します。問題を再現するために書き起こしたデータです。実際の入試の採点方法とは関係ありません。

[![第1回の合計と0で補完した場合の違い](examples/ja.png)](https://fengmc2001.github.io/sql_university_research-public/)

## 第1回の最初の3人

| ID | 読解 | 数学 | 2科目そろったときの合計 | 空欄を0にした場合 |
| --- | ---: | ---: | ---: | ---: |
| S01 | 32 | 未記録 | 未確定 | 32 |
| S02 | 32 | 0 | 32 | 32 |
| S03 | 0 | 0 | 0 | 0 |

2科目の得点がそろった9人の平均は **54.2点** です。空欄を0にして12人全員で平均すると **46.2点** になります。分母が違うので、この差から欠測した人の成績までは分かりません。

## 読み込みと検索

[CSV](fixtures/demo.csv) の「読解」は第1回にも第2回にもあります。[読み込み処理](scores.py)では、見出しの上段と下段の組で列を識別しています。全角の数字は半角に直し、空欄は `NULL` にします。数値として解釈できない文字や満点を超える値があれば処理を止めます。

[テーブル](schema.sql)の主キーは、得点については ID、試験回、科目の組です。`COUNT(score)` は0点を数え、`NULL` は数えません。

```sql
CASE WHEN COUNT(score) = 2 THEN SUM(score) END AS total
```

手元の [Flask 版](app.py)は、条件を変えるたびに SQLite で検索します。公開ページでは、あらかじめ同じ SQL で64通りの組み合わせを計算しました。[テスト](test_scores.py)で、画面に渡す全件を API の応答と照合しています。

## 実行方法

Python 3.12 を使っています。リポジトリのルートで実行してください。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python app.py
```

[手元の画面](http://127.0.0.1:5050/) · [第2回で得点に空欄がある行を取得](http://127.0.0.1:5050/api/scores?session=2&gaps=1)

静的版は標準ライブラリだけで作れます。

```sh
python3 build.py
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

[静的版](http://127.0.0.1:8080/)の「CSV を保存」で、絞り込んだ結果を出力できます。未記録の欄は空のままです。
