# Python API reference

Generated from the docstrings in the [`aumrie`](https://github.com/darg-labs/aumrie/tree/main/aumrie)
package by static analysis, so nothing here needs the heavy extras installed.

aumrie is an early prototype that is being rebuilt. The API is not stable and
may change between development snapshots; nothing in it has been evaluated
against human-checked ground truth (see [Claims](../../../CLAIMS.md)).

| Page | Modules |
|---|---|
| [Inventory](inventory.md) | `aumrie.inventory`: typed schema, snapshot reader, repair step, take/put event log |
| [VLM client](vlm.md) | `aumrie.vlm`: the OpenAI-compatible client and the fake client used in tests |
| [MQTT output](mqtt.md) | `aumrie.mqtt`: inventory and take/put events over MQTT, Home Assistant discovery |
| [Interaction](interaction.md) | `aumrie.interaction`: slicing, tracking, clips, judgements, the VLM clip reader, the evaluation manifest |
| [Detection](detect.md) | `aumrie.detect`: open-vocabulary, SSD and YOLO backends, sharpest-crop selection, label helpers |
| [Annotation and augmentation](annotate.md) | `aumrie.annotate` and `aumrie.augment` |
| [Command line](cli.md) | `aumrie.cli`: the `aumrie` command |
