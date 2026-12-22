# snapset: a small labelled photo set for snapshot reads

43 openly licensed photos from Wikimedia Commons, with hand-made item lists, for
benchmarking snapshot reads ([#5](https://github.com/darg-labs/aumrie/issues/5)).
Scored by [`benchmarks/score_snapset.py`](../../benchmarks/score_snapset.py).

**Read this before using any number computed on it:**

- **The labels were made by an AI assistant (Claude) looking at each 1024 px
  image, with a single annotator. No human has checked them.** Treat them as a
  rough reference, not ground truth.
- **The set is small**: 38 storage photos and 5 dishes, with
  198 confidently labelled items in all. Two pairs of photos show the same fridge
  (`fridge-07`/`fridge-08`, `fridge-24`/`fridge-25`).
- **It is not the sealed door-interaction evaluation set** described in
  [`docs/eval-protocol.md`](../../docs/eval-protocol.md). It has no take/put events,
  no video and no people, and it is public, so models and prompts can be tuned to
  it. Use it as a dev set for snapshot reads only.

## Contents

| Kind | Location | Images | IDs |
|---|---|---|---|
| storage | fridge | 25 | `fridge-01` to `fridge-25` (3 are drinks-only) |
| storage | freezer | 3 | `freezer-01` to `freezer-03` |
| storage | pantry | 5 | `pantry-01` to `pantry-05` |
| storage | cupboard | 5 | `cupboard-01` to `cupboard-05` |
| dish | other | 5 | `dish-01` to `dish-05` (a control for storage-vs-dish routing) |

- `images/<id>.jpg`: the Commons 1280 px thumbnail, resized (Lanczos) to a 1024 px
  long side (never upscaled; `fridge-21` stays 544x726), re-encoded as JPEG quality
  88 with no EXIF.
- `sources.json`: Commons page, title, author, licence and SHA-256 per image.
- `labels.json`: per image `kind`, `location`, `items` (`name`, `aliases`, `count`
  or null), `uncertain` and `notes`.

Label conventions:
- `items` lists only what a careful viewer can identify at 1024 px, once per item
  type, with generic names and brand or regional names as aliases.
- `uncertain` lists things that are visible but not identifiable; naming them is
  neither required nor penalised. Visible non-food objects (ice trays, cleaning
  products, a colander) are listed there too, marked "(non-food)".
- `location` uses `pantry` for open shelving and walk-in pantries, and `cupboard`
  for kitchen cabinets.
- In all: 198 items and 171 uncertain entries.

## How it was selected

- **Search:** Wikimedia Commons categories (open and domestic refrigerators, food
  in refrigerators, pantries, kitchen cupboards and shelves, food storage,
  freezers, meals) and full-text searches. This found about 2,750 titles. 1,848
  had an accepted licence and a short side of at least 480 px.
- **Screening:** 127 were shortlisted by title and screened by eye, and 43 were
  kept. Rejected:
  - empty fridges;
  - shop, bar and supermarket displays;
  - adverts and illustrations;
  - dark or blurred photos;
  - **any photo showing a person, or only a hand**;
  - one photo with a legible phone number;
  - one photo with no stated author.
  The three photos in `data/samples/` were excluded.
- **Licences:** only CC0, public domain, CC BY and CC BY-SA were accepted, read
  from the Commons API (`extmetadata.LicenseShortName`). Breakdown:
  CC BY 2.0: 9, Public domain: 9, CC BY-SA 4.0: 8, CC BY-SA 3.0: 7, CC0 1.0: 3, CC BY 4.0: 3, CC BY-SA 2.0: 3, CC BY-SA 3.0 de: 1.
  - `cupboard-01` and `fridge-21` were GFDL uploads that Commons relicensed to
    CC BY-SA 3.0 in the 2009 licence migration.
  - Where the Commons author field was empty, the author below is the uploading
    Commons user, for own-work uploads.

## Attribution and licences

Each photo keeps its own licence; they are **not** under the repository's Apache-2.0
licence. CC BY and CC BY-SA require attribution as below. The images here are
modified: resized and re-encoded. CC BY-SA images carry share-alike terms for
adaptations. The labels and `sources.json` are CC BY 4.0 (Darg Labs contributors).

| ID | Commons file | Author | Licence | SHA-256 (committed file) |
|---|---|---|---|---|
| `fridge-01` | [2022-05-04 12 30 11 Interior of an old Kenmore refrigerator-freezer in the Franklin Farm section of Oak Hill, Fairfax County, Virginia.jpg](https://commons.wikimedia.org/wiki/File:2022-05-04_12_30_11_Interior_of_an_old_Kenmore_refrigerator-freezer_in_the_Franklin_Farm_section_of_Oak_Hill,_Fairfax_County,_Virginia.jpg) | Famartin | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | `82c75e0001725f8af971368840ef72e98a04e5c722b88daad4bd6e76456c1a8c` |
| `fridge-02` | [Carp in the refrigerator.JPG](https://commons.wikimedia.org/wiki/File:Carp_in_the_refrigerator.JPG) | MOs810 | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | `fffe97329a6f2df05275a1725a76ae4608d4903c757ba256c1c092ac373c4f45` |
| `fridge-03` | [Fridge contents.jpg](https://commons.wikimedia.org/wiki/File:Fridge_contents.jpg) | Panamitsu | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | `ee8696ed31be2c6281b5bb6a799d1127de7ddee05349353db55af857705656b1` |
| `fridge-04` | [Freezerwithbeer.jpg](https://commons.wikimedia.org/wiki/File:Freezerwithbeer.jpg) | Fabricio Zuardi from São Carlos, Brazil | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `924b59c38a7f2e9d5129d047bb0ceec7da88076d46d0c11abd2b7df82358748a` |
| `fridge-05` | [Fridgeinterior.jpg](https://commons.wikimedia.org/wiki/File:Fridgeinterior.jpg) | Seasonsgreetings at English Wikipedia | [Public domain]() | `4098b3dbbab4ff2a267f3c8ef5c358ce156341ee696041f69140648cadcd4560` |
| `fridge-06` | [Frigo contenant des fruits et légumes.jpg](https://commons.wikimedia.org/wiki/File:Frigo_contenant_des_fruits_et_légumes.jpg) | de la nourriture saine | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | `1f60a13dc555471b1fa3071818c32fe8abfe2d3b402649ab56532854b82d27d7` |
| `fridge-07` | [Fruits and Vegetables in Refrigerator - 50838357566.jpg](https://commons.wikimedia.org/wiki/File:Fruits_and_Vegetables_in_Refrigerator_-_50838357566.jpg) | Alabama Extension | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | `91f8d31e3a95c3ed3bf78f9e59119e876c9f767e3304cef84f13095789301824` |
| `fridge-08` | [Vegetables in Refrigerator Bin.jpg](https://commons.wikimedia.org/wiki/File:Vegetables_in_Refrigerator_Bin.jpg) | Alabama Extension | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | `9b5201bc7a963e9e5ad1ecd8c944287f2123e7ad63462cf204c2c007388dee2f` |
| `fridge-09` | [Gfp-fridge-contents.jpg](https://commons.wikimedia.org/wiki/File:Gfp-fridge-contents.jpg) | Yinan Chen | [Public domain](https://web.archive.org/web/20230926203737/https://creativecommons.org/licenses/publicdomain/) | `8f8e6e1baa2e15a49888c384e5b2d05497f7a5f07aeb46b875cec542e39e9d0c` |
| `fridge-10` | [Egg in fridge.jpeg](https://commons.wikimedia.org/wiki/File:Egg_in_fridge.jpeg) | User:Rijans007 | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | `35ca29497834018e1f561cff7278e1825e7bc1a3cd872dd140520eb558a361dc` |
| `fridge-11` | [Inside domestic refrigerator.JPG](https://commons.wikimedia.org/wiki/File:Inside_domestic_refrigerator.JPG) | Cosoleto | [Public domain]() | `2822b3071c5c59322ad07ec1cc37b6d767024afaedf8436d8e6be51afeda74be` |
| `fridge-12` | [Inside of double sided refrigerator.jpg](https://commons.wikimedia.org/wiki/File:Inside_of_double_sided_refrigerator.jpg) | Candeadly | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | `65e54768a2b9a99c0b641589d4a97ca482c294d2eeda8b0c0e5f5b3df9b71523` |
| `fridge-13` | [Kuehlschrank by-RaBoe.jpg](https://commons.wikimedia.org/wiki/File:Kuehlschrank_by-RaBoe.jpg) | Ra Boe / Wikipedia | [CC BY-SA 3.0 de](https://creativecommons.org/licenses/by-sa/3.0/de/deed.en) | `ad636228f0379798d0428afe99a0c961101a1c92fa0e88211a6af77c37d03748` |
| `fridge-14` | [Kühlschrank ist bereit für die Feier.jpg](https://commons.wikimedia.org/wiki/File:Kühlschrank_ist_bereit_für_die_Feier.jpg) | domjisch | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0) | `5addccb3428c7f8057c060b5042860264911f7d80f9c293196b10dd9b214fec1` |
| `fridge-15` | [Master Cleanse refrigerator.jpg](https://commons.wikimedia.org/wiki/File:Master_Cleanse_refrigerator.jpg) | Casey Serin | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `e2bfc96086717fe57679e62a8adb0f179d91139d92848a55bf1b5bc1dba10293` |
| `fridge-16` | [New Fridge (373767749).jpg](https://commons.wikimedia.org/wiki/File:New_Fridge_(373767749).jpg) | Martin Cathrae from Charlottetown, PE, Canada | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0) | `17677d03489338d7ec9d8959636135d621349dcc6aa850e70e72ad2eb2b413ba` |
| `fridge-17` | [Open crisper drawers.jpg](https://commons.wikimedia.org/wiki/File:Open_crisper_drawers.jpg) | Yoninah | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | `3b5af61bb9a0ef86c31773652f4722730d24a45c2506806c9a078c8040456b87` |
| `fridge-18` | [Our fridge full of toxic European Fanta, Oreos and water - Hotel Oceano Atlantico - Portimao - The Algarve, Portugal (1469042173).jpg](https://commons.wikimedia.org/wiki/File:Our_fridge_full_of_toxic_European_Fanta,_Oreos_and_water_-_Hotel_Oceano_Atlantico_-_Portimao_-_The_Algarve,_Portugal_(1469042173).jpg) | Glen Bowman from Newcastle, England | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `2c2952a21c91ac6e115e4b833a667acbdb501f5acb813459efe20b58479c2f1b` |
| `fridge-19` | [Soju assortiment in fridge door.jpg](https://commons.wikimedia.org/wiki/File:Soju_assortiment_in_fridge_door.jpg) | Aaaatu | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | `aadec77b43ac6f1a61ad350ea9f8bbc9a0e349d71f7830f3ba4bc993b7b547ae` |
| `fridge-20` | [The good stuff (2188675868).jpg](https://commons.wikimedia.org/wiki/File:The_good_stuff_(2188675868).jpg) | John Johnston | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `415ab88b3aaf28073f1a2d4ebf5b3e02cbaefe9d64240cff7fca03a468b8ae54` |
| `fridge-21` | [Typicalfridge.jpg](https://commons.wikimedia.org/wiki/File:Typicalfridge.jpg) | SteBee (Commons user SteBee~commonswiki; author assumed from upload, no machine-readable author) | [CC BY-SA 3.0](http://creativecommons.org/licenses/by-sa/3.0/) | `38773e06e3fe3aea396c90967acd03e608859c983a3b517e331419c1ea7de287` |
| `fridge-22` | [Two milk gallons in refrigerator door.agr.jpg](https://commons.wikimedia.org/wiki/File:Two_milk_gallons_in_refrigerator_door.agr.jpg) | ArnoldReinhold | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | `2f3bda44f6dc86d27488033a25efe6b5c010b45d3d898fa00a0f2b740229ee59` |
| `fridge-23` | [冷蔵庫 (38057816245).jpg](https://commons.wikimedia.org/wiki/File:冷蔵庫_(38057816245).jpg) | Pete Birkinshaw | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `661a0d2faf9c47f1245a2495a2cddd011be5f31397d1828e13154347ed97dc8a` |
| `fridge-24` | [Food Safety - Cut Waste in Refrigerators (20200608-FSIS-LSC-0086).jpg](https://commons.wikimedia.org/wiki/File:Food_Safety_-_Cut_Waste_in_Refrigerators_(20200608-FSIS-LSC-0086).jpg) | USDAgov | [Public domain]() | `370637054c1a3e67ce687996d28c9312c57601a0658e9537b6aac75e87233d38` |
| `fridge-25` | [Food Safety - Cut Waste in Refrigerators (20200605-FSIS-LSC-0017).jpg](https://commons.wikimedia.org/wiki/File:Food_Safety_-_Cut_Waste_in_Refrigerators_(20200605-FSIS-LSC-0017).jpg) | USDAgov | [Public domain]() | `37495fdf56a04429fe71ce6c63a0cd4e46f7ac7839b8c820ccdbf641985a3eb4` |
| `freezer-01` | [Bags of frozen fruit in the freezer.jpg](https://commons.wikimedia.org/wiki/File:Bags_of_frozen_fruit_in_the_freezer.jpg) | Shixart1985 | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `9274bdd40b809254be2ee4baa49750bc28ec7db80878b09cc21b1e0adcb147c7` |
| `freezer-02` | [HK domestic refrigerator Icebox VITA Fast foods.JPG](https://commons.wikimedia.org/wiki/File:HK_domestic_refrigerator_Icebox_VITA_Fast_foods.JPG) | SHOLYWOD (Commons user SHOLYWOD~commonswiki; author assumed from upload, no machine-readable author) | [Public domain]() | `79723c107984a8f7c2a7af7a03879a7745ebbe78089b51c97f1069a9df868ba7` |
| `freezer-03` | [Zamrzivač.jpg](https://commons.wikimedia.org/wiki/File:Zamrzivač.jpg) | Tiefkuehlfan | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/deed.en) | `6fa66e6af154b10dccae9dfaaad7884d09614b27d5d5a3f7599b52636e1e76eb` |
| `pantry-01` | [Container storage at a kitchen pantry with different types of food items in jars and bottles at home.jpg](https://commons.wikimedia.org/wiki/File:Container_storage_at_a_kitchen_pantry_with_different_types_of_food_items_in_jars_and_bottles_at_home.jpg) | Shixart1985 | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `2f9496293a6122ed788b26ee78614f8ede246e41da78e4c3751a87e1688b3a8a` |
| `pantry-02` | [Pantry 2.JPG](https://commons.wikimedia.org/wiki/File:Pantry_2.JPG) | KDFernandez | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | `cce11b1962934e1835d695fbadbd14cdce69bbfe1c7d537dd0afd932a61720ff` |
| `pantry-03` | [Residential-pantry.jpg](https://commons.wikimedia.org/wiki/File:Residential-pantry.jpg) | Tysto | [Public domain]() | `6c0676f7e80f00b41b5ca5dd1e11a8d40c635d576f71c367af7f27a8531de989` |
| `pantry-04` | [Vorratskammer.jpg](https://commons.wikimedia.org/wiki/File:Vorratskammer.jpg) | ChristianSW | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | `470a4caded9c649493bd9059b826ce197caaa2064991ffb0f3caeaa8f33af641` |
| `pantry-05` | [Built-in pantry.jpg](https://commons.wikimedia.org/wiki/File:Built-in_pantry.jpg) | Downtowngal | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | `db945e12eb8a02c195e99149d54dfe9870494f426b3d5b18f493b970095d1b28` |
| `cupboard-01` | [Food on shelf.jpg](https://commons.wikimedia.org/wiki/File:Food_on_shelf.jpg) | Jaranda (Commons user Jaranda~commonswiki; own work per file description) | [CC BY-SA 3.0](http://creativecommons.org/licenses/by-sa/3.0/) | `69f71bb3108f87a445f034fd20683fe55e1ebbf1fb23450a8afc7bf3d7f417aa` |
| `cupboard-02` | [Gfp-spices-and-stuff.jpg](https://commons.wikimedia.org/wiki/File:Gfp-spices-and-stuff.jpg) | Yinan Chen | [Public domain](https://web.archive.org/web/20230926203737/https://creativecommons.org/licenses/publicdomain/) | `08d5d8e82cc7ba4b504618e45394c8df3008a4646ce4403b203ec8b0cef376f2` |
| `cupboard-03` | [Glass jars, glass bottles in the kitchen, Rostov-on-Don, Russia.jpg](https://commons.wikimedia.org/wiki/File:Glass_jars,_glass_bottles_in_the_kitchen,_Rostov-on-Don,_Russia.jpg) | Vyacheslav Argenberg | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0) | `7441e7678055322d7588313980a0e98bb0517f1adf5327be6da73c9c48a047f3` |
| `cupboard-04` | [Herbs and Spices storage in the kitchen.jpg](https://commons.wikimedia.org/wiki/File:Herbs_and_Spices_storage_in_the_kitchen.jpg) | Stonesynergyimages | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | `20e16666baed7e85b88e3ca7b231086d1f9478f3c027ecf256370b02f81f26bd` |
| `cupboard-05` | [Stocked Pantry (49688549956).jpg](https://commons.wikimedia.org/wiki/File:Stocked_Pantry_(49688549956).jpg) | Ajay Suresh from New York, NY, USA | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `0977308436fbc0bc91587ab5a7248fe0349df77a1c7bd08f2a863f8832b9befa` |
| `dish-01` | [Chicken potatos green beans dinner on plate.jpg](https://commons.wikimedia.org/wiki/File:Chicken_potatos_green_beans_dinner_on_plate.jpg) | Infrogmation of New Orleans | [CC BY 2.0](https://creativecommons.org/licenses/by/2.0) | `6aa8beef8dfe9b5bf384097c7fbf06fe2f7e124c4dcdf31896efe9474815fee1` |
| `dish-02` | [Dinner meal MyPlate 20210810-FNS-UNC-0016.jpg](https://commons.wikimedia.org/wiki/File:Dinner_meal_MyPlate_20210810-FNS-UNC-0016.jpg) | U.S. Department of Agriculture | [Public domain]() | `9c351b021dd7d652d7fdc39b740b48611e5527f38ece9adccdd6407a511d0692` |
| `dish-03` | [Carnitas plate lunch or dinner.jpg](https://commons.wikimedia.org/wiki/File:Carnitas_plate_lunch_or_dinner.jpg) | Checkingfax | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0) | `95538047d24e5aeb0282dd113b02b0596fc2ec4b6fdedd6ad9d6db9cd6d118ef` |
| `dish-04` | [Lunch dish (pumpkin sauce, potatoes and chicken steak).jpg](https://commons.wikimedia.org/wiki/File:Lunch_dish_(pumpkin_sauce,_potatoes_and_chicken_steak).jpg) | Petar Milošević | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0) | `0e1f8ad74e44285f74ec1c56baba0fdeef031c68eda6c3cec5e69273d55880f8` |
| `dish-05` | [Loco Moco.jpg](https://commons.wikimedia.org/wiki/File:Loco_Moco.jpg) | christian razukas from Honolulu, Hawaii | [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0) | `204229dc6ec5357cbdf9c2c3f6b3916eac3281deb07c4ae0a5010e08a51119a2` |
