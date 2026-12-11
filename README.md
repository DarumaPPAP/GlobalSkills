# GlobalSkills

汎用Agent Skillsの開発・検証用。skills/ に本体、evals/ にSkill自体の評価ケース。プロジェクトの実測データは [DevelopmentEvidence](https://github.com/DarumaPPAP/DevelopmentEvidence) へ分離。Private・PR運用。

初期Skill: skills/development-verification/。DevelopmentEvidenceのDrive保管・整理も同Skillの参照規約で扱う。実AgentによるEvalsは未実施。

```bash
python tools/validate.py
```

## 技術知識

[knowledge/](knowledge/README.md) にプロジェクト横断の設計判断・適用条件・失敗条件を整理する。Skill本体・Skill評価・プロジェクト実測データとは区別する。
