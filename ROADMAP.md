# aumrie roadmap

Every line below is one issue. Status, size and priority live on the
[Darg Labs roadmap board](https://github.com/orgs/darg-labs/projects/1) (area: Perception).
Nothing goes on this page without an issue. To pick something up, comment on the issue
(see [`CONTRIBUTING.md`](CONTRIBUTING.md)).

## Now

- Write the consent, licensing and split protocol for a sealed door-interaction evaluation set ([#1](https://github.com/darg-labs/aumrie/issues/1)). Written: [`docs/eval-protocol.md`](docs/eval-protocol.md).
- Benchmark the pinned small open VLMs for snapshot reads on CPU: speed and schema validity, not accuracy ([#5](https://github.com/darg-labs/aumrie/issues/5)).
- Benchmark OWLv2 and Grounding DINO item localisation on CPU ([#6](https://github.com/darg-labs/aumrie/issues/6)).
- Fix auto mode reading storage photos as dishes and pantries as fridges, as seen in the CPU receipt ([#7](https://github.com/darg-labs/aumrie/issues/7)).
- Add property-based tests for applying take/put events to an inventory ([#9](https://github.com/darg-labs/aumrie/issues/9)).
- Test the web app's S3 storage backend against MinIO in CI ([#10](https://github.com/darg-labs/aumrie/issues/10)).
- Refuse non-local requests to the web app unless explicitly allowed ([#11](https://github.com/darg-labs/aumrie/issues/11)).
- Write a step-by-step tutorial for snapshot mode on a laptop CPU with llama.cpp ([#12](https://github.com/darg-labs/aumrie/issues/12)).
- Document the clip directory format and judgement rows with a worked example ([#13](https://github.com/darg-labs/aumrie/issues/13)).
- Verify that the legacy `[interaction]` pose extra installs on a clean CPU machine, and record working versions ([#14](https://github.com/darg-labs/aumrie/issues/14)).
- Benchmark the slicer on seeded synthetic pose tracks with known take/put segments ([#40](https://github.com/darg-labs/aumrie/issues/40)).
- Turn judgements into inventory events from the command line ([#24](https://github.com/darg-labs/aumrie/issues/24)).
- Record the VLM request settings in every snapshot receipt ([#26](https://github.com/darg-labs/aumrie/issues/26)).
- Print the exact prompt for each snapshot mode ([#25](https://github.com/darg-labs/aumrie/issues/25)).
- Preview the interaction zone on a camera frame ([#27](https://github.com/darg-labs/aumrie/issues/27)).
- Add Python 3.13 to CI ([#31](https://github.com/darg-labs/aumrie/issues/31)).

## Next

- Record a first dev split of consented door-interaction clips with take/put labels ([#2](https://github.com/darg-labs/aumrie/issues/2)).
- Add an `aumrie eval` command that scores judgements with confidence intervals ([#3](https://github.com/darg-labs/aumrie/issues/3)).
- Compare pose-only, VLM-only and combined take/put judgements on the same clips ([#4](https://github.com/darg-labs/aumrie/issues/4)).
- Improve snapshot recall on fridge door shelves and stop duplicate item rows ([#8](https://github.com/darg-labs/aumrie/issues/8)).
- Add a maintained CPU pose backend alongside the legacy mmcv-full 1.5 stack ([#15](https://github.com/darg-labs/aumrie/issues/15)).
- Fit the slicer's thresholds and door zone on dev clips instead of the 2024 hand-tuned values ([#16](https://github.com/darg-labs/aumrie/issues/16)).
- Add a live camera source (USB, RTSP) feeding the pose trigger and slicer ([#33](https://github.com/darg-labs/aumrie/issues/33)).
- Check the MQTT discovery configs against a pinned Home Assistant container in CI ([#49](https://github.com/darg-labs/aumrie/issues/49)).
- Remove the Home Assistant entities a node announced (`aumrie mqtt --remove`) ([#50](https://github.com/darg-labs/aumrie/issues/50)).
- Blur faces in clips and keyframes using the pose keypoints, as a first privacy layer ([#36](https://github.com/darg-labs/aumrie/issues/36)).
- Export the SSDlite item detector to ONNX and run it with ONNX Runtime on CPU ([#35](https://github.com/darg-labs/aumrie/issues/35)).
- Find what stops repetition loops in schema-constrained snapshot reads ([#41](https://github.com/darg-labs/aumrie/issues/41)).
- Measure what asking for boxes costs in latency and item recall ([#42](https://github.com/darg-labs/aumrie/issues/42)).
- Measure snapshot latency against image size on CPU ([#43](https://github.com/darg-labs/aumrie/issues/43)).
- Write a camera setup guide: mounting, resolution and choosing the zone ([#28](https://github.com/darg-labs/aumrie/issues/28)).
- Support sideways-mounted cameras ([#29](https://github.com/darg-labs/aumrie/issues/29)).
- Show the grounded boxes in the web app feed ([#30](https://github.com/darg-labs/aumrie/issues/30)).
- Add a CPU-only Dockerfile for amd64 and arm64 ([#32](https://github.com/darg-labs/aumrie/issues/32)).

## Later

- Run the pose trigger on an edge board (Raspberry Pi 5 or Jetson-class) and record frames per second ([#17](https://github.com/darg-labs/aumrie/issues/17)).
- Decide whether item crops need deblurring, and add a deblur step if they do ([#18](https://github.com/darg-labs/aumrie/issues/18)).
- Publish take/put events and the live inventory over ROS 2 for home robots ([#38](https://github.com/darg-labs/aumrie/issues/38)).
- Export clips and judgements as a LeRobot dataset ([#39](https://github.com/darg-labs/aumrie/issues/39)).
- Add a Picamera2 frame source for Raspberry Pi camera modules ([#34](https://github.com/darg-labs/aumrie/issues/34)).
- Add RT-DETR as an Apache-2.0 closed-set item detector ([#37](https://github.com/darg-labs/aumrie/issues/37)).
