# 怎么检查改写结果

在项目目录里运行以下两条命令。检查用的是编写好的例子，无须联网或提供账号。

```sh
python3 -m unittest discover -s tests -v
python3 tests/acceptance.py
```

第一条检查每项规则，第二条从命令行模拟整个过程。例如，只给一份稿子、免问理由不在原话里、确认的是班主任却写成了另一种角色，都不该直接交付。

[查看自动检查记录](https://github.com/SherryLi-vc/oral-to-prompt/actions/workflows/checks.yml)

## 哪些还需要人看

- 检查引用能否在摘录里找到，不能证明摘录一定真实。
- 角色说法不同，有时只是换了个词。请对照用户原话再决定。
- 测试里的网址和评阅人是示例。不同助手能否自动识别技能、实际对话是否好用，还需要在使用时确认。

[查看例子](examples/) · [了解如何复核](../scripts/README.md)
