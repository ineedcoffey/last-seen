# Last Seen — Çalışma Rehberi (SENG 465 final sınavı için)

> Ekip: Senanur Çinkil · Berkay Bostan · Ali Baran Gündoğan
> Bu rehberi baştan sona okuyan biri projenin her dosyasını anlatabilmeli. Hoca herkese her yerden soru soracak; "o kısmı ben yazmadım" kabul edilmiyor.
> Kod terimleri İngilizce bırakıldı (kodda nasıl geçiyorsa öyle). Bütün sayılar koddan ve `docs/figures/summary.md` dosyasından alındı.

## İçindekiler
1. Projeyi 5 dakikada anlamak
2. Çalıştırma ve sınav demo senaryosu
3. Klasör yapısı ve iki katman
4. Bir turun yolculuğu: `GameState.step()`
5. Dosya dosya anlatım
6. Algoritmalar: A*, Greedy, BFS, belief state
7. Görüş, görüş hattı, koni, sezgi, gri örtü
8. Kameralar ve alarm
9. Saklanma ve belief hilesi
10. Harita ve çözücü
11. Deney sonuçları
12. Ortam türü ve ajan türü
13. Neden minimax / alpha-beta kullanmadık
14. Testler
15. Config: hangi sayı neyi değiştirir
16. Olası sınav soruları (Türkçe, 48 soru)
17. English Q&A (24 questions)
18. Bilinen sınırlamalar ve "neden böyle yaptık" kararları
19. Sözlük

---

## 1. Projeyi 5 dakikada anlamak

**Ne?** "Last Seen" sıra tabanlı (turn-based) bir gizlilik (stealth) oyunu. Oyuncu bir hırsız. Bir ofis binasının kasasındaki hazineyi (`$`) alıp çıkışa (`E`) yakalanmadan ulaşmak zorunda.

**Neden?** Ders şunu istiyor: oyun derste anlatılan bir algoritmayı kullanmalı. Biz dört tane kullanıyoruz ve hepsini elle yazdık:
- **A\*** (görevli kovalarken, rotaya dönerken, arama hedefine yürürken),
- **Greedy Best-First Search** (kovalama için seçilebilir; karşılaştırma için),
- **BFS** (arama hedefi seçmek, alarmda en yakın görevlileri bulmak),
- **Belief state** (görevliler oyuncuyu kaybedince "nerede olabilir" kümesi).

**Nasıl oynanır?**
- Harita 40 × 25 kare. Her tuş bir tur: önce oyuncu hareket eder, sonra görevliler ve kameralar.
- Ok tuşları / WASD hareket, Space bekleme. Duvara ya da görevliye yürümek reddedilir ve tur geçmez.
- Görevliler 90° koni, 5 kare menzil ile görür. Kameralar 60° koni, 6 kare menzil ile görür. Duvarlar görüşü keser.
- Oyuncu 360°, 6 kare görür. Göremediği yerler gri örtü (fog) altındadır.
- Görevli seni görürse **kovalar** (turda 2 kare koşar). Kaybederse belief ile **arar**, 15 tur sonra pes edip rotasına **döner**.
- Kamera seni görürse **alarm** çalar: yürüme mesafesine göre en yakın 2 görevli koşarak gelir.
- **Saklanma yerine** (`H`) kimse görmeden girersen görünmez olursun.
- Bir görevli senin karene girerse kaybedersin. Yanında durmak yakalanmak değildir.

**En önemli üç cümle (sınavda ilk söylenecekler):**
1. "Bütün algoritmaları kütüphane kullanmadan elle yazdık. Oyun, Lab ve deneyler **aynı** kodu çalıştırıyor."
2. "Oyun mantığı (`core`) Pygame'den tamamen ayrı. Bu sayede 162 otomatik testle her kuralı kanıtlıyoruz."
3. "Haritanın çözülebilir olduğunu bir çözücü (solver) ile kanıtladık. Çözücünün bulduğu 118 turluk çözüm gerçek oyunda da kazanıyor."

---

## 2. Çalıştırma ve sınav demo senaryosu

### Kurulum ve komutlar
```bash
uv sync                                   # Python 3.15 + paketler (.venv)
uv run last-seen                          # oyunu aç
uv run pytest -q                          # bütün testler (164 test, ~2 saniye)
uv run ruff check .                       # kod stili kontrolü
uv run python -m last_seen.tools.solve    # çözücü: haritanın çözümünü yazdırır
uv run python -m last_seen.experiments.compare   # deney + grafikler
uv run python -m last_seen.ui.screenshots        # poster ekran görüntüleri
```
`uv`, Python sürümünü ve paketleri yöneten bir araç. `uv run X`, X komutunu projenin sanal ortamında çalıştırır.

### Demo senaryosu (tuş tuş)
Her demo menüden **Start game** ile başlar. `R` her zaman oyunu sıfırlar. Bu diziler deterministik: oyunda rastgelelik yok, her seferinde aynı sonucu verir.

**Demo 1 — Normal oyun ve gri örtü (30 saniye)**
1. Start game. Oyuncu sol ortada (1,12). Görebildiğin alan açık, gerisi gri örtü altında.
2. Birkaç kez sağa git (`→`). Görüş alanının duvarlarla nasıl kesildiğini göster.
3. Söylenecek: "Görmediğim yerde görevli, kamera ve görüş konisi çizilmiyor. Ama binanın planı soluk görünüyor (`FOG_SHOWS_LAYOUT = True`)."

**Demo 2 — Debug açık, bir görevli görüyor ve kovalıyor**
1. `R`, sonra `Tab` (debug aç). Örtü kalkar. Bütün koniler, yollar ve panelde görevli tablosu görünür.
2. Tuşlar: `→` 10 kez, sonra `↓` 2 kez (dizi: `RRRRRRRRRRDD`).
3. 12. turda olaylarda `t12: g5 spotted the player` yazar. g5'in satırı `CHASE -> (11,14) A* 6 nodes` olur.
4. Göster: g5'in yeşil yol çizgisi, açılan kareler (açıktan koyuya renk = açılış sırası).
5. `G` bas: kovalama algoritması Greedy olur, panelde "Chase algorithm: Greedy Best-First" yazar.
6. Söylenecek: "Görevli beni gördü. Alarm yok, sadece o görevli kovalıyor. Turda 2 kare koşuyor ve her adımdan sonra yakalama kontrolü var, yani üstümden atlayamaz."

**Demo 3 — Kamera alarmı, kaçış, saklanma, belief hilesi (en güçlü demo)**
1. `R`, `Tab` açık kalsın.
2. Dizi: `RRRRUUUUURRUUURDUDUDDDRRUDLLDLLLLLDL` (36 hamle). Önemli anlar:
   - **t25:** `c2 raised the alarm: g5, g1 respond`. Kuzeybatı kamerası seni gördü. g5 ve g1 yürüme mesafesine göre en yakın iki görevli (tek BFS).
   - **t26:** `c2 lost the player`, `g1 responds to the alarm, searching`, `g5 ... searching`. Belief başladı. Camgöbeği kareler "oyuncu burada olabilir" demek.
   - Hamleler boyunca panelde `Belief |b| = ... +eklenen / -çıkarılan` değişir. Yeşil nokta = PREDICT ekledi, pembe çarpı = UPDATE çıkardı.
   - **t36:** `you slipped into the hiding spot unseen`. (2,9)'daki dolaba kimse görmeden girdin, oyuncu yarı saydam çizilir.
3. Sonra `Space` ile 3 kez bekle.
   - Görevliler dolabın karesine bakar, oyuncuyu görmez ve kareyi belief'ten **çıkarır**. Belief boşalır.
   - **t39:** `g1 gave up, returning`, `g5 gave up, returning`, `the alarm is over`.
4. Söylenecek: "Belief state'in değişmez kuralı (invariant): oyuncu görülmüyorsa gerçek karesi hep belief içindedir. Tek bilerek yapılan istisna saklanmak. Görevliler saklanma karesini boş sanıyor, bu yüzden kandırılıyorlar."

**Demo 4 — Algorithm Lab: A* ile Greedy farkı**
1. `Esc` (menü) → Algorithm Lab (ya da oyunda `L`). Başlangıç S = (1,12), hedef G = hazine (26,6) hazır gelir.
2. `1` (A*), `Space` ile birkaç adım: paneldeki `g`, `h`, `f = g + h` değerlerini göster. Mavi = frontier (sınır), turuncu = açılmış düğümler.
3. `Enter`: A* sonucu **yol 31, 93 düğüm**.
4. `2` (Greedy), `Enter`: **yol 47, 76 düğüm**. Greedy daha az düğüm açtı ama yolu 16 adım daha uzun! Kuzey koridoruna "hedefe yakın görünüyor" diye saptı.
5. `3` (BFS), `Enter`: **yol 31, 414 düğüm**. BFS de optimal ama çok daha fazla düğüm açıyor.
6. `N`: açılış sıra numaraları. `R`: sıfırla. Sol tık = yeni başlangıç, sağ tık = yeni hedef.

**Demo 5 — Lab belief modu**
1. Lab'da `B`. Koridorda bir kareye sol tık: `b = {kare}`, |b| = 1.
2. `P` (PREDICT): komşular eklenir (yeşil nokta).
3. Yakına sağ tık: gözlemci (görevli) konur. `F` ile döndür.
4. `U` (UPDATE): gözlemcinin gördüğü kareler çıkarılır (pembe çarpı). Panelde kaç kare çıktığı yazar.
5. Söylenecek: "Slayttaki PREDICT ve UPDATE tam olarak bu (SearchInComplexEnvs.pdf, slayt 58)."

**Demo 6 — Kazanma (isteğe bağlı)**
`uv run python -m last_seen.tools.solve` komutu 118 harflik bir dizi yazar (`U R D L` hareket, `.` bekleme). Bu diziyi oyunda tuş tuş oynarsan kazanırsın.

---

## 3. Klasör yapısı ve iki katman

```
src/last_seen/
  config.py            bütün sayılar ve renkler (tek yerde)
  core/                oyun mantığı — Pygame YOK
    grid.py            karo tipleri, koordinat, komşular, mesafeler
    mapfile.py         harita dosyasını okuma + doğrulama
    geometry.py        açı, Bresenham çizgisi, görüş hattı, koni testi
    vision.py          bir gözlemcinin gördüğü kareler
    search/            base.py, astar.py, greedy.py, bfs.py, __init__.py (route_loop)
    belief.py          BeliefState (PREDICT / UPDATE)
    actors.py          Player, Guard, Camera veri sınıfları
    cameras.py         kamera tarama, nişan alma, görüş
    alarm.py           alarmda en yakın görevliler (tek BFS)
    guard_ai.py        arama hedefi (BFS), yol planlama, devriye adımı
    game.py            GameState: tur sırası
    solver.py          haritanın çözülebilir olduğunun kanıtı
    lab.py             Lab mantığı (adım adım arama, belief deneme)
  experiments/compare.py   A* / Greedy / BFS karşılaştırması
  tools/solve.py           çözücüyü komut satırından çalıştırır
  ui/                      Pygame-ce: pencere ve çizim
    app.py board.py overlays.py panel.py assets.py text.py screenshots.py
    scenes/ menu.py game_scene.py lab_scene.py
assets/maps/main.txt       40 × 25 ana harita
tests/                     core/ ve ui/ testleri, küçük test haritaları
docs/                      build-guide, progress, bu rehber, figures/, poster/ (teslim edilen poster)
scripts/make_submission.sh teslim zip'i
```

### Neden iki katman? Neden `core` Pygame kullanmıyor?
- `core` sadece saf Python. Pencere açmadan çalışır.
- **Test edilebilirlik:** bir kuralı test etmek için pencere gerekmez. 164 test 2 saniyede biter.
- **Ölçülebilirlik:** deneyler (`compare.py`) ve çözücü (`solver.py`) aynı oyun motorunu kullanır.
- **Doğruluk:** oyunu çizen kod kuralları değiştiremez. UI durumu sadece `GameState.step()`, `set_chase_algorithm()` ve `LabSession` metotlarıyla değiştirir.
- Bir test (`test_core_is_pygame_free`) bunu zorunlu kılar: bütün `core` modüllerini ayrı bir süreçte içe aktarır ve `"pygame" not in sys.modules` olduğunu kontrol eder.

---

## 4. Bir turun yolculuğu: `GameState.step()`

`core/game.py` içindeki gerçek kod:
```python
def step(self, action: Action) -> bool:
    if not self.legal(action):
        return False
    self._run_turn(action)
    self._log_events()
    return True

def _run_turn(self, action: Action) -> None:
    self.turn += 1
    self.events.clear()
    self.guard_steps_this_turn.clear()
    if self.knowledge.belief is not None:
        self.knowledge.belief.begin_turn()
    self._move_player(action)
    if self._check_win():
        return
    if self.knowledge.belief is not None:
        self.knowledge.belief.predict(self.grid)  # the player may have moved one tile
    self._perceive()
    self._resolve_hiding()
    if self._guard_phase():
        return
    self._camera_phase()
    self._perceive()
    if self._check_capture():
        return
    self._end_turn()
```

Adım adım (tasarım belgesindeki 13 adım):
1. **Geçerlilik:** Oyun bittiyse ya da hamle duvara veya görevliye gidiyorsa `False` döner. **Hiçbir şey değişmez, tur artmaz** (`legal()`).
2. `turn += 1`, bu turun olay listesi temizlenir, belief'in "eklenen/çıkarılan" işaretleri sıfırlanır (`begin_turn()`).
3. **Oyuncu hareketi** (`_move_player`): `$` üstüne gelirse hazineyi alır. `H`'den çıkarsa `hidden = False`. Başka bir kareden `H`'ye girerse `entered_hide_this_turn = True` olur (gizli olup olmadığına 7. adımda karar verilir). `H` üstünde beklemek durumu değiştirmez.
4. **Kazanma kontrolü:** çıkışta ve hazine elindeyse `WON`. Bu kontrol, kimse bakmadan önce yapılır.
5. **PREDICT:** belief varsa, oyuncu bir kare yürümüş olabilir, komşular eklenir.
6. **Algılama** (`_perceive`): bütün görevlilerin ve kameraların gördüğü kareler hesaplanır, oyuncu görüldü mü bakılır, bilgi güncellenir.
7. **Saklanma kararı** (`_resolve_hiding`): `H`'ye bu tur girildiyse ve 6. adımda kimse görmediyse `hidden = True`. Görüldüyse oyuncu "açıkta" (exposed) kalır.
8. **Görevli aşaması** (`_guard_phase`): görevliler id sırasıyla önce karar verir (`_decide`), sonra hareket eder (`_move_guard`). **Her tek adımdan sonra** görevli oyuncunun karesindeyse `LOST`.
9. **Kamera aşaması:** takip etmeyen her kamera bir adım tarar (`sweep`).
10. **Tekrar algılama** (görevliler ve kameralar hareket etti).
11. **Yakalama kontrolü:** bir görevli oyuncunun karesindeyse `LOST`.
12. **Tur sonu** (`_end_turn`): hiçbir alarm görevlisi cevap vermiyorsa alarm biter. Kimse kovalamıyor veya aramıyorsa, alarm görevlisi kalmadıysa ve oyuncu şu an görülmüyorsa belief ve son görülme konumu silinir.
13. `True` döner.

`GameState.__init__` de bir kez `_perceive()` çağırır (tur 0). Böylece ilk karede kimin neyi gördüğü doğrudur.

**Hoca burada ne sorabilir?**
- "Neden iki kez algılama var?" Çünkü 6. adımda oyuncu yeni yerinde. Görevliler bu bilgiyle karar verir. 10. adımda ise görevliler ve kameralar hareket etmiş. Hareketten sonra oyuncuyu görebilirler, bu da bir sonraki turun bilgisi olur.
- "Neden kazanma kontrolü algılamadan önce?" Çıkışa hazineyle basan oyuncu kaçmış sayılır. O an görülmesi önemli değil.
- "Geçersiz hamle neden tur ilerletmiyor?" Duvara yürümek bir eylem değildir. İlerletseydi oyuncu duvara basarak "bekleyebilirdi" ve bu kafa karıştırırdı. Test: `test_illegal_move_does_not_advance_turn`.

---

## 5. Dosya dosya anlatım

### `config.py`
- **Amaç:** her ayarı ve rengi tek yerde tutmak.
- `Config` bir `@dataclass(frozen=True)`. Frozen = değiştirilemez, oyun sırasında kurallar yanlışlıkla değişemez. `DEFAULT = Config()`.
- `MAIN_MAP`, `SPRITES_DIR`, `ROOT` yolları ve `GUARD_COLORS` (görevli renkleri) burada.
- **Soru:** "Görevlinin görüş menzilini nasıl değiştirirsin?" Cevap: `Config(GUARD_RANGE=6)` ile yeni bir config oluşturup `GameState`'e veririm. Kod değişmez.

### `core/grid.py`
- `Pos = tuple[int, int]` → `(x, y)`, x = sütun, y = satır, y aşağı doğru artar.
- `Tile` enum: `WALL "#"`, `FLOOR "."`, `START "P"`, `TREASURE "$"`, `EXIT "E"`, `HIDE "H"`.
- `DIRS = {"N": (0,-1), "E": (1,0), "S": (0,1), "W": (-1,0)}`. **Sıra N, E, S, W.** Her arama komşuları bu sırayla açar, bu yüzden sonuçlar deterministik.
- `Grid.is_wall(p)`: harita dışı da duvar sayılır. Bu sayede çağıran kod sınır kontrolü yapmak zorunda kalmaz.
- `Grid.neighbors(p, allow_hide, extra)`: yürünebilir 4 komşu. `H` karesi sadece `allow_hide` ise ya da `extra` içindeyse dahil edilir.
- `player_neighbors(grid)`: oyuncu `H`'ye girebilir. `guard_neighbors(grid, allowed_hide)`: görevli `H`'ye giremez, **tek istisna** açıkta kalan oyuncunun karesi (gelip yakalayabilsin diye).
- `manhattan(a,b) = |dx| + |dy|` (sezgisel fonksiyon), `euclid` (görüş menzili), `direction_name` (komşu karenin yön adı).
- **Soru:** "Görevliler neden saklanma karesine giremiyor?" Yoksa her saklanma yerini arayıp bulurlardı ve saklanmanın anlamı kalmazdı. Arama hedefi seçen BFS de `guard_neighbors` kullanır, yani görevliler saklanma yerlerini asla aramaz.

### `core/mapfile.py`
- Harita formatı: `[grid]`, `[guards]`, `[cameras]` bölümleri. Yorumlar `;` ile başlar (`#` olamaz, çünkü `#` duvar).
- `GuardSpec(id, route)`, `CameraSpec(id, wall, facing, sweep_min, sweep_max, step, fov)`. `eye` özelliği = duvar + bakış yönü (kameranın önündeki zemin karesi).
- `Level(name, grid, start, treasure, exit, guards, cameras)`.
- `MapFormatError` hata mesajında **her zaman satır numarası** var.
- Kontroller: dikdörtgen olmayan satır, çerçevede boşluk, P ve $ tam bir tane, E en fazla bir tane (yoksa çıkış = başlangıç), bilinmeyen karakter, duvarda veya `H` üstünde durak, kamera duvarda değil, kamera duvara bakıyor, tarama sınırı [-90, 90] dışında, min > max, step ≤ 0, tekrar eden id, ardışık duraklar arasında görevli yolu yok (`route_loop` ile, A*).
- **Soru:** "Kötü bir haritayı nasıl yakalıyorsun?" `test_errors_have_line_numbers` 16 farklı hatalı haritayı dener ve her birinde satır numaralı hata bekler.

### `core/geometry.py`
- `FACING_DEG = {"E": 0, "S": 90, "W": 180, "N": 270}`. Ekranda y aşağı arttığı için güney 90°.
- `line_cells(a, b)`: Bresenham çizgisi, iki uç dahil.
- `has_line_of_sight(grid, a, b)`: aradaki (uçlar hariç) karelerin hiçbiri duvar değilse `True`. Uçlar kontrol edilmez, yani bir duvar karesinin kendisi görülebilir (örtüde duvarlar görünsün diye).
- `angle_to(a, b)`: `atan2(dy, dx)` derece, `[0, 360)`.
- `signed_angle_diff(a, b)`: a'dan b'ye dönüş, `(-180, 180]` aralığında. **0/360 sınırını doğru yönetir:** 350 → 10 = +20.
- `in_cone(origin, facing, fov, rng, target)`: kendi karesi her zaman `True`. Öklid mesafe ≤ menzil ve |açı farkı| ≤ fov/2. Kenardaki kareler (tam 45° gibi) için küçük bir tolerans (`_EPS`) var.

### `core/vision.py`
- `visible_tiles(grid, origin, facing_deg, fov, rng)`: menzil karesindeki her kare için koni testi + görüş hattı. `facing_deg=None` → 360° (oyuncu).

### `core/search/` (Bölüm 6'da ayrıntılı)
- `base.py`: `SearchEvent(expanded, added, g, h)`, `SearchResult(algorithm, path, expanded, cost, time_ms)`, `run(gen)` üreteci sonuna kadar çalıştırır ve süreyi ölçer. `reconstruct` ebeveyn bağlarını izleyip yolu kurar.
- `astar.py`, `greedy.py`, `bfs.py`: her biri bir `*_steps` üreteci ve onu çalıştıran düz bir fonksiyon.
- `__init__.py`: `STEPPERS`, `SEARCHES`, `DISPLAY_NAMES`, `route_loop`.
- `route_loop(neighbors, waypoints)`: devriye döngüsü. Ardışık duraklar arasında A* yolları birleştirilir ve sondan başa dönülür. Döngü ilk kareyi sonda tekrar etmez.

### `core/belief.py` (Bölüm 6.4)
- `BeliefState`: `tiles`, `last_added`, `last_removed`, `begin_turn()`, `predict(grid)`, `update(seen_empty)`, `reset(p)`, `is_empty()`.

### `core/actors.py`
- `GuardState`: `PATROL`, `CHASE`, `SEARCH`, `RETURN`.
- `Player(pos, has_treasure, hidden, entered_hide_this_turn)`.
- `Guard`: `loop` (devriye döngüsü), `loop_index`, `resume_index` (kovalamadan sonra döneceği nokta), `state`, `responding` (alarm görevlisi mi), `target`, `path`, `search_turns`, `last_search` (bu turki yol araması), `last_target_search` (son BFS hedef seçimi), `sees_player`.
- `Guard.from_spec`: ilk durağa konur, döngünün sonraki karesine bakar.
- `Camera`: `wall`, `facing`, `eye`, `sweep_min/max`, `step`, `fov`, `offset`, `direction`, `tracking`. `angle = (FACING_DEG[facing] + offset) % 360`.

### `core/cameras.py`
- `sweep(cam)`: `offset += step * direction`. Sınıra gelince sınıra sabitlenir ve yön değişir. Örnek (−30..30, step 15): −15, 0, 15, 30, 15, 0.
- `aim_at(cam, target)`: istenen ofset = `signed_angle_diff(bakış, hedef açı)`, sonra `[sweep_min, sweep_max]` aralığına kırpılır.
- `camera_view`: göz karesinden görüş.

### `core/alarm.py`
- `nearest_guards(neighbors, source, guard_positions, k)`: tek BFS. Bölüm 8.

### `core/guard_ai.py`
- `choose_search_target`: BFS ile "belief içinde ve başka görevlinin hedefi olmayan" en yakın kare. Böyle bir kare yoksa paylaşmaya izin vererek tekrar dener.
- `plan_path(algorithm, ...)`: `SEARCHES[algorithm]` çağırır.
- `next_patrol_tile(guard)`: döngüdeki sonraki kare.

### `core/game.py`
- `Status` (`PLAYING/WON/LOST`), `Action` (`UP/RIGHT/DOWN/LEFT/WAIT`, `delta`), `Knowledge(last_seen, seen_now, belief)`.
- `GameState`: Bölüm 4'teki tur. Önemli özel metotlar:
  - `_perceive`: görüşler, algılama, `Knowledge`, alarm, kamera takibi, UPDATE.
  - `_decide`: görevli durum makinesi (aşağıda).
  - `_decide_search`: arama hedefini tutar ya da seçer, 15 turdan sonra ya da belief boşsa pes eder.
  - `_move_guard` ve `_step_guard`: hız kadar adım, her adımdan sonra yakalama kontrolü.
  - `_ensure_belief`: oyuncu kaybolunca belief'i başlatır.
  - `_raise_alarm`: en yakın 2 görevliyi çağırır.
  - `_guard_nb`: görevli komşu fonksiyonu (açıktaki oyuncunun `H` karesi hariç `H` yok).
- `log`: bütün olaylar tur numarasıyla (panelde son 5 tanesi görünür).
- `ghost=True`: oyuncu asla görülmez ve yakalanmaz (sadece çözücü için).

**Görevli durum makinesi (`_decide`):**
```
görüyor  ya da  (alarm görevlisi ve kamera görüyor)  → CHASE, hedef = oyuncu
değilse: CHASE idi ya da (alarm görevlisi ve hâlâ PATROL)  → SEARCH (search_turns = 0)
SEARCH:  search_turns ≥ 15  veya belief boş  veya hedefe ulaşılamıyor → RETURN
         değilse hedefi tut / yeni hedef seç (BFS), search_turns += 1
RETURN:  dönüş karesine (loop[resume_index]) vardı → PATROL
PATROL:  döngüde bir sonraki kare
```
Hızlar: `PATROL` ve `RETURN` 1, `CHASE` ve `SEARCH` 2 kare/tur. Algoritmalar: `CHASE` → seçilen kovalama algoritması (A* veya Greedy), diğer bütün yürümeler → A*.

### `core/solver.py` (Bölüm 10)
- `build_timeline`, `solve`, `naive_route_is_safe`, `shortest_route`, `actions_to_text`.

### `core/lab.py`
- `LabSession`: `step()` üreteçten bir olay alır. `explored` listesine ekler, `frontier` kümesini günceller (açılanı çıkar, eklenenleri koy). Bitince aramayı **bir kez daha tek seferde** çalıştırıp dürüst `time_ms` alır, çünkü adım adım çalışma insanın bekleme süresini de içerirdi.
- Belief modu: `belief_reset`, `place_observer`, `rotate_observer`, `belief_predict`, `belief_update` (çıkarılan kare sayısını döner).

### `experiments/compare.py` (Bölüm 11)
- `sample_pairs` (seed 465), `run_comparison`, `write_outputs` (CSV, 4 grafik, `summary.md`).

### `tools/solve.py`
- Çözücüyü çalıştırır, en kısa rota ve çözüm uzunluğunu, oranı ve eylem dizisini yazdırır.

### `ui/` dosyaları
- `app.py`: `App` pencereyi açar, sahne yığını (scene stack) tutar. Pencere `SCALED` modunda: oyun hep 1440 × 700 çizilir, SDL bunu büyütülmüş pencereye ya da tam ekrana orantılı ölçekler ve fare koordinatlarını da çevirir. F11 veya Cmd+F / Ctrl+F tam ekranı açıp kapatır. `frame(events, dt)` bir kare işler. Testler bunu pencere olmadan çağırır. `run()` ana döngü.
- `scenes/menu.py`: Start game, Chase algorithm, Algorithm Lab, Quit.
- `scenes/game_scene.py`: `KEYMAP` (tuş → `Action`), Tab/G/L/R/Esc. Hamle sadece `state.step()` ile yapılır, geçersiz hamle `False` döner ve hiçbir şey olmaz.
- `scenes/lab_scene.py`: Lab'ın girişi ve çizimi. Mantık `LabSession`'da.
- `board.py`: sabit katman (önbellekli), hazine, koniler, örtü, sezgi parıltısı, kameralar (duvarın bakış kenarında), görevliler, oyuncu, kazandın/kaybettin kutusu.
- `overlays.py`: debug çizimleri: açılış sırasına göre renk (`order_color`), belief, yollar.
- `panel.py`: panel içeriği önce düz veri olarak (`panel_rows`, `panel_lines`) üretilir, sonra çizilir. Bu yüzden test edilebilir.
- `assets.py`: `SpriteBank` (sprite yoksa `None` → şekil çizilir).
- `text.py`: yazı tipi önbelleği ve `draw_text`.
- `screenshots.py`: poster görüntüleri. Sahneler elle kurulmadı. Küçük bir beam search ile gerçek oyun konumları bulundu.

---

## 6. Algoritmalar

### 6.0 Ortak arayüz ve "adım üreteci"
Her algoritma **bir kez** yazıldı, Python generator olarak. Generator, `yield` ile adım adım değer veren bir fonksiyon. Her düğüm açılışında bir `SearchEvent` verir, sonunda `SearchResult` döner.
- Oyun düz fonksiyonu çağırır (`astar(...)`): o da üreteci sonuna kadar çalıştırır (`run`).
- Lab aynı üreteci `next()` ile tek tek ilerletir.
- Deneyler yine aynı fonksiyonları çağırır.

Yani Lab'da gördüğünüz, oyunun gerçekten kullandığı koddur.

Ortak kurallar (hepsi testli):
- Komşu sırası N, E, S, W.
- Başlangıç = hedef → yol `(start,)`, maliyet 0, hiç düğüm açılmaz.
- Yol yok → `path = None`, `cost = None`.
- `expanded` = açılış sırası (ziyaret sırası). `nodes_expanded` = açılan düğüm sayısı, yani "ne kadar iş yapıldı".

### 6.1 BFS (Breadth-First Search) — Searching.pdf, "Uninformed Search", slayt 39–49, 79
- **Fikir:** en sığ açılmamış düğümü aç (slayt 40). Frontier bir **FIFO kuyruğu** (`deque`).
- **Bizim kod:** `parent` sözlüğü hem ebeveyn bağı hem "ziyaret edildi" kümesi. **Hedef testi düğüm üretildiğinde** yapılır (early goal test). Slayt 79: *"BFS can be modified to apply goal test when a node is generated"*. Bu güvenli, çünkü her adım 1 maliyetli. Bir düğüm ilk üretildiğinde zaten en sığ derinliğindedir.
- **Hedef bir koşul olabilir:** `goal` bir kare ya da bir fonksiyon (predicate) olabilir (`_goal_test`). "Belief içinde ve rezerve değil" gibi.
- **Özellikler (slayt 49):** Tam (complete): evet (b sonluysa). Zaman: O(b^d). Bellek: O(b^d). Optimal: adım maliyeti 1 ise evet.
- Bizim ızgarada graph search olarak: her kare en fazla bir kez açılır. Zaman ve bellek O(V + E). Ana haritada V = 670 yürünebilir kare.
- **Oyunda nerede?** (1) Arama hedefi seçimi (`choose_search_target`). (2) Alarmda en yakın görevliler (`nearest_guards`).
- **Neden BFS?** Hedef tek bir kare değil, bir **koşul**: "en yakın belief karesi", "en yakın görevliler". A* için tek bir hedef kare ve ona göre sezgisel gerekir. BFS ise yürüme mesafesi sırasıyla genişlediği için koşulu sağlayan ilk kare en yakın olandır.

```python
for nb in neighbors(node):
    if nb in parent:
        continue
    parent[nb] = node
    depth[nb] = depth[node] + 1
    added.append(nb)
    if is_goal(nb):                                  # early goal test
        yield SearchEvent(node, tuple(added), depth[node], None)
        return found("bfs", parent, nb, expanded)
    queue.append(nb)
```

### 6.2 Greedy Best-First Search — Searching.pdf, slayt 82, 86–95
- **Fikir:** hedefe **en yakın görünen** düğümü aç: f(n) = h(n) (slayt 86). Şimdiye kadarki maliyeti (g) yok sayar.
- **Bizim kod:** öncelik kuyruğu (`heapq`), öncelik `(h, sayaç)`. `parent` = ulaşılan kareler, `closed` = açılanlar. Bir kare frontier'a sadece **ilk** ulaşıldığında eklenir. Hedef testi açılışta yapılır.
- **Özellikler (slayt 95):** Tam: hayır (döngüye girebilir). Ama "tekrarlanan durum kontrolüyle sonlu uzayda tam". Bizde `closed` ve `parent` kümeleri var, yani bizim graph-search sürümümüz sonlu haritada her zaman bitiyor. Zaman: O(b^m), ama iyi sezgisel çok iyileştirir. Bellek: O(b^m). **Optimal: hayır.**
- **Optimal olmadığının haritadan gerçek örneği:**
  - Lab'da başlangıç (1,12), hedef hazine (26,6): A* **31** adım, Greedy **47** adım. Greedy sağa ve yukarı "hedefe yaklaşıyorum" diye gidip kuzey koridorundan dolanıyor.
  - Test haritası `tests/maps/greedy_trap.txt`: A* 16, Greedy 18. Greedy hazineye doğru giden alt koridora çekiliyor ama o koridor sonda kıvrılıyor. Üst koridor önce uzaklaştırıyor (h büyüyor), ama daha kısa.
  - Deney: 300 çiftin %39'unda Greedy'nin yolu optimalden uzun (ortalama %8.9 daha uzun).
- **Oyunda nerede?** `G` ile seçilirse kovalama. Görevli daha az hesap yapar ama bazen gereksiz dolaşır.

### 6.3 A* — Searching.pdf, slayt 96–108, 109–112, 115
- **Fikir:** f(n) = g(n) + h(n). g = şimdiye kadarki maliyet, h = hedefe tahmini maliyet (slayt 96).
- **Sezgisel fonksiyon:** Manhattan mesafesi. Slayt 109'daki 8-puzzle örneğinin h2'si ("total Manhattan distance").
- **Admissible (kabul edilebilir):** h(n) ≤ h\*(n), yani asla fazla tahmin etmez. 4 yönlü, adım maliyeti 1 olan ızgarada hedefe ulaşmak için en az |dx| + |dy| adım gerekir. Duvarlar sadece uzatır. Yani Manhattan asla gerçek mesafeyi aşmaz.
- **Consistent (tutarlı):** h(n) ≤ c(n, n') + h(n'). Bir adımda Manhattan en fazla 1 değişir, adım maliyeti de 1. Slayt 115: her tutarlı sezgisel kabul edilebilirdir. Tutarlı sezgiselle bir duruma ilk ulaşıldığında optimal yol üzerindedir.
- **Optimallik:** admissible h + hedef testi **açılışta** (kuyruktan çıkarken) → A* en kısa yolu bulur (slayt 103, 108). Hedef testini üretimde yapsaydık, daha pahalı bir yoldan gelen hedefi erken kabul edebilirdik.
- **Bizim kod:**
```python
_, h, _, node = heapq.heappop(frontier)
if node in closed:
    continue  # stale entry: this node was already expanded via a cheaper path
closed.add(node)
expanded.append(node)
if node == goal:  # goal test on expansion keeps A* optimal
    yield SearchEvent(node, (), g[node], h)
    return found("astar", parent, goal, expanded)
for nb in neighbors(node):
    new_g = g[node] + 1
    if nb in closed or new_g >= g.get(nb, new_g + 1):
        continue
    g[nb] = new_g
    parent[nb] = node
    nh = manhattan(nb, goal)
    heapq.heappush(frontier, (new_g + nh, nh, next(tie), nb))
```
  - Öncelik `(f, h, sayaç)`: f eşitse hedefe daha yakın olan (küçük h) önce, o da eşitse önce eklenen. Bu sonucu deterministik yapar.
  - **Bayat kayıt (stale entry):** Python'un `heapq`'unda "önceliği azalt" işlemi yok. Daha iyi bir yol bulunca düğümü tekrar ekliyoruz. Eski kayıt kuyrukta kalıyor. Çıkınca `closed` içindeyse atlıyoruz.
  - `new_g >= g.get(nb, new_g + 1)`: komşu daha önce aynı ya da daha iyi maliyetle bulunduysa atla. Hiç bulunmadıysa varsayılan `new_g + 1` olduğu için koşul yanlış olur ve eklenir.
- **Özellikler (slayt 108):** Tam: evet. Zaman: kötü durumda üstel O(b^d) (bizim ızgarada en kötü O(E log V)). Bellek: bütün düğümleri tutar. Optimal: evet (admissible h ile).
- **Dominance (slayt 111):** h2 (Manhattan) h1'den (yanlış yerdeki taş sayısı) büyük veya eşit, bu yüzden daha az düğüm açar. Bizde h = 0 olsaydı A* BFS gibi davranırdı. Manhattan ile 6.6 kat daha az düğüm açıyor.
- **Oyunda nerede?** Kovalama (varsayılan), rotaya dönüş, arama hedefine yürüme, haritadaki devriye döngülerini kurma (`route_loop`).
- **Neden A*?** Tek, bilinen bir hedef var (oyuncunun ya da hedef karenin konumu). En kısa yolu, BFS'ten çok daha az düğümle buluyor.

### 6.4 Belief state — SearchInComplexEnvs.pdf, slayt 43, 56–62
- **Slayttaki fikir:** Kısmen gözlemlenebilir bir ortamda ajan hangi durumda olduğunu bilmez. Bunun yerine "olası durumlar kümesi" (belief state) tutar (slayt 56: başlangıç belief'i {1,3}). Her adımda:
  - **PREDICT(b, a):** eylemden sonra olası durumlar (slayt 58),
  - **UPDATE(b̂, o):** gözlemle uyuşan durumları bırak (slayt 58),
  - bu tahmin–gözlem–güncelleme döngüsüne slayt 62'de "recursive state estimator" deniyor.
- **Bizim uyarlamamız:** slayttaki ajan **kendi** durumunu bilmiyor. Bizde görevliler **oyuncunun** konumunu bilmiyor. Mantık aynı: tahmin et, gözle, güncelle.
- **Kod:**
```python
def predict(self, grid: Grid) -> None:
    new = {q for p in self._tiles for q in grid.neighbors(p, allow_hide=True)}
    self._added = new - self._tiles
    self._tiles |= new

def update(self, seen_empty: Iterable[Pos]) -> None:
    removed = self._tiles.intersection(seen_empty)
    self._tiles -= removed
    self._removed |= removed
```
- PREDICT: oyuncu bir tur içinde en fazla 1 kare yürüyebilir (veya bekler). Bu yüzden her karenin yürünebilir komşuları eklenir. `H` dahil, çünkü oyuncu oraya girebilir. Duvar hariç.
- UPDATE: bir görevli veya kamera bir kareyi görüp orada oyuncuyu görmediyse kare çıkarılır.
- **Başlangıç:** kimse oyuncuyu görmüyorsa, bir son görülme konumu varsa ve bir görevli kovalıyor veya arıyorsa `b = {last_seen}`. Oyuncu o görülmeden sonra hareket ettiyse hemen bir PREDICT (Bölüm 18'de neden).
- **Görülünce:** belief silinir (`None`), `last_seen` = oyuncunun konumu.
- **Değişmez kural (invariant):** oyuncu görülmediği sürece gerçek karesi hep belief içindedir. İstisna: oyuncu saklanıyorsa, bilerek. Test: `test_invariant_random_walk` (300 turluk rastgele yürüyüş, seed 465).
- **Kullanımı:** arayan görevli BFS ile en yakın belief karesini seçer, A* ile oraya yürür. Hedefe varınca ya da hedef belief'ten çıkınca yeni hedef seçer. Birden çok arayan görevli farklı hedefler seçer (rezervasyon).
- **Bitiş:** tekrar görülürse `CHASE`. Belief boşalırsa ya da 15 tur geçerse `RETURN`.
- **Karmaşıklık:** |b| en fazla yürünebilir kare sayısı (670). PREDICT O(|b|·4), UPDATE O(görülen kare).

### 6.5 Hangi algoritma nerede (özet tablo)

| Durum | Algoritma | Neden |
|---|---|---|
| CHASE (kovalama) | A* (varsayılan) veya Greedy (`G`) | tek hedef: oyuncu |
| RETURN (rotaya dönüş) | A* | tek hedef: dönüş karesi |
| SEARCH — hedef seçimi | BFS | hedef bir koşul: "en yakın belief karesi" |
| SEARCH — hedefe yürüme | A* | hedef artık tek bir kare |
| Alarm — kim gelecek | BFS (tek BFS, alarm noktasından) | "yürüme mesafesine göre en yakın 2 görevli" |
| Devriye döngüsü (yükleme anında) | A* (`route_loop`) | duraklar arası en kısa yol |
| Görüş | geometri (arama değil) | koni + menzil + Bresenham |

---

## 7. Görüş, görüş hattı, koni, sezgi, gri örtü

- **Görüş bir arama algoritması DEĞİL, geometri.** Bunu sınavda açıkça söyleyin.
- Bir kare görünür ⇔ (1) Öklid mesafesi ≤ menzil, (2) bakış yönüyle açı farkı ≤ fov/2, (3) aradaki Bresenham çizgisinde duvar yok. Gözlemcinin kendi karesi her zaman görünür.
- Görevli bakış yönü: son adımının yönü (N/E/S/W). Hareket etmediyse yönü korur.
- Kamera bakış yönü: duvarın baktığı yön + tarama ofseti.
- Oyuncu: 360°, menzil 6.
- Saklanma yerleri görüşü **kesmez**, sadece duvarlar keser.
- **Bresenham** (`line_cells`): iki kare arasındaki düz çizginin hangi karelerden geçtiğini sadece tam sayılarla hesaplayan klasik algoritma.
- **Açı kuralı:** 0 = doğu, 90 = güney, 180 = batı, 270 = kuzey (ekranda y aşağı arttığı için).
- **Sezgi (sensing, erken uyarı):** oyuncunun göremediği ama mesafesi ≤ (menzil + 1) olan görevli ve kameralar parlar (görevli kırmızımsı, kamera sarımsı). Duvarlar sezgiyi kesmez. Amaç: oyuncu görülmeden önce mutlaka uyarılsın (`GameState.sensed()`).
- **Gri örtü (fog):** oyuncunun şu an görmediği kareler gri. Örtü altında görevli, kamera ve koni çizilmez. Kat planı soluk görünür (`FOG_SHOWS_LAYOUT = True`), çünkü 40×25 haritada sadece 6 kare görüşle oynamak imkânsız olurdu. Hırsız binanın planını önceden çalışmış gibi düşünün.
- **Debug (Tab):** örtü kalkar, her şey görünür.

---

## 8. Kameralar ve alarm

### Kamera
- Bir **duvar karesine** monte edilir ve açık bir tarafa bakar. Çizimde duvarın o kenarında küçük bir cihaz olarak görünür.
- **Göz karesi (eye)** = duvar + bakış yönü. Görüş buradan hesaplanır.
- **Tarama:** ofset her tur `step` kadar değişir, sınırda durup döner. 360° dönmez, sınırlar [-90, 90] içinde.
- **Takip:** kamera oyuncuyu görünce taramayı bırakır ve her algılamada oyuncuya döner (sınırlar içinde kırpılarak). Oyuncu sınır, menzil ya da görüş hattı dışına çıkarsa kaybeder ve kaldığı ofsetten taramaya devam eder.
- **Kuzeye bakan kamera ve 0/360 sınırı:** kuzey 270°. Kuzeydoğudaki hedef ~315°, kuzeybatıdaki ~225°. `signed_angle_diff` bunu −180..180 aralığına çevirir, yani +45 ve −45 olur. Test: `test_aim_wraps_for_north_facing`.
- Kamera yakalayamaz, sadece alarm verir.
- **Ana haritadaki 4 kamera:** c1 kasa kapısının önü (duvar 27,11, güneye, −50..50), c2 kuzeybatı kavşağı (11,0, güneye, −30..30), c3 çıkışa yakın orta koridor (34,11, güneye, −60..60), c4 doğu koridoru ve kasanın doğu kapısı (32,5, batıya, −30..30).

### Alarm
- Alarm yokken bir kamera oyuncuyu görürse alarm çalar.
- **Yürüme mesafesine göre** (kuş uçuşu değil) en yakın 2 görevli cevap verir (`ALARM_RESPONDERS = 2`).
- **Tek BFS:** alarm noktasından (oyuncunun konumu) görevlilerin yürüyebildiği karelerde bir BFS başlatılır. BFS kareleri mesafe sırasıyla açar. Bu yüzden görevlilerin karelerine ulaşma sırası, mesafe sırasıdır. Aynı mesafedekiler id sırasına göre. Ulaşılamayan görevli atlanır (2'den az görevli gelebilir).
```python
for event in bfs_steps(neighbors, source, lambda _p: False):
    depth = event.g if event.g is not None else 0
    if len(found) >= k and depth > found[k - 1][0]:
        break
    found.extend((depth, gid) for gid in by_tile.get(event.expanded, []))
    found.sort()
```
  Hedef asla sağlanmaz (`lambda _p: False`), BFS'i biz durdururuz: k. görevli bulunduktan ve o mesafe geçildikten sonra (eşitler de toplanmış olur).
- Cevap verenler koşar. Kamera görüyorsa oyuncunun konumunu kovalarlar. Kamera kaybedince son görülme konumuna gidip belief ile ararlar. 15 tur ya da boş belief sonrası rotalarına döner ve cevap vermeyi bırakırlar.
- Cevap veren kimse kalmayınca alarm biter.
- Çağrılmayan görevliler devriyeye devam eder.
- Alarm sürerken kamera oyuncuyu tekrar görürse mevcut görevliler tekrar kovalar, yeni görevli çağrılmaz.
- Görevlinin kendisi oyuncuyu görürse **alarm çalmaz**, sadece o görevli kovalar.
- **Neden kuş uçuşu değil?** Duvarın arkasındaki görevli kuş uçuşu yakın ama yürüyerek çok uzak olabilir. Test: `test_nearest_by_walking_not_air`.

---

## 9. Saklanma ve belief hilesi

- Oyuncu `H`'ye girdiği tur, ilk algılamada (6. adım) **kimse görmediyse** `hidden = True` olur (7. adım).
- Gizli oyuncu **asla algılanmaz**. Görevli dolaba bakar, oyuncuyu görmez ve kareyi belief'ten **çıkarır**. Görevliler kandırılır.
- Biri girerken gördüyse oyuncu **açıkta (exposed)**: hâlâ görünür ve kare kovalama hedefi olur. Görevliler normalde `H`'ye giremez, ama bu tek kare onlar için yürünebilir olur (`_guard_nb`). Gelip yakalarlar. Test: `test_player_seen_entering_hide_gets_caught`.
- `H` üstünde beklemek durumu değiştirmez. `H`'den çıkmak gizliliği bitirir.
- **Değişmez kural ve bilerek yapılan istisna:** normalde oyuncunun gerçek karesi belief'ten asla çıkmaz, çünkü oyuncu görülmediyse o kare "boş görüldü" sayılmaz. Gizliyken ise kare görülüyor ve oyuncu algılanmıyor. Bu yüzden kare çıkarılır. Bu bir hata değil, oyunun mekaniği. Test: `test_hidden_player_is_invisible_and_tile_leaves_belief`.
- Arama hedefi seçen BFS `H`'ye girmediği için görevliler saklanma yerlerini asla "aramaz".

---

## 10. Harita ve çözücü

### Ana harita (`assets/maps/main.txt`, 40 × 25)
- Ofis binası. 2 kare genişliğinde koridorlar: kuzey (y=1–2), orta (y=12–13) ve üç dikey (x=10–11, 20–21, 30–31).
- 7 ofis (içlerinde masa var) ve iki kapılı bir **kasa** (güney kapısı (26,11), doğu kapısı (29,6)). Kasaya en az 2 yol var.
- Başlangıç P = (1,12) (orta koridorun batı ucu), hazine $ = (26,6) (kasa), çıkış E = (38,13) (doğu uç). Çıkış ayrı bir tarafta, bu yüzden soygun gidiş-dönüş değil bir rota.
- 5 görevli: g1 orta koridor (12,12)↔(30,12); g2 kasanın batı tarafı (24,5)↔(24,9); g3 kuzey koridoru (10,1)↔(31,1); g4 doğu ofisi (33,7)↔(38,7); g5 batı dikey koridorun güneyi (11,14)↔(11,22).
- 4 kamera (Bölüm 8).
- 8 saklanma yeri: (2,9), (17,5), (23,9) kasanın içinde, (27,16) kasa kapısının altında, (37,5), (2,16), (14,22), (37,22). Hiçbiri bir görevlinin devriye döngüsünde değil (testli).
- Yürünebilir kare sayısı: 670. Hepsi başlangıçtan ulaşılabilir (testli).
- **Neden koridorlar 2 kare?** Kameranın göz karesi her zaman görünür (kendi karesi). 1 karelik koridorda kamera geçişi tamamen kapatırdı. 2 kare genişlikte her kameranın yanından geçecek bir şerit kalır.

### Çözücü (`core/solver.py`) — haritanın çözülebilir olduğunun kanıtı
- **Ana fikir:** oyuncu hiç görülmezse görevliler sadece devriye atar, kameralar sadece tarar. Dünya oyuncuya bağlı değildir ve önceden kaydedilebilir.
- **1) `build_timeline`:** gerçek bir `GameState`'i **hayalet modda** (ghost) çalıştırır: oyuncu hep bekler, asla görülmez, asla yakalanmaz. Her tur t için kaydeder:
  - `visible[t]`: turun sonunda görülen kareler (t = 0 ilk algılama),
  - `guard_steps[t]`: o tur görevlilerin bastığı kareler,
  - `guard_end[t]`: tur sonundaki görevli konumları.
- **2) `solve`:** durumlar `(tur, konum, hazine var mı, gizli mi)` üzerinde **tur katmanlarıyla BFS**. t'den t+1'e bir hamle şu koşullarla geçerli:
  - hedef kare yürünebilir ve `guard_end[t]` içinde değil (görevlinin karesine giremezsin),
  - hazine ve çıkış ile kazanma → hemen kabul (oyunda da kazanma kontrolü kimse bakmadan önce),
  - oyuncu hamleden sonra gizli (görülmeden `H`'ye girdi veya gizliyken aynı `H`'de kaldı) **ya da** kare `visible[t]` ve `visible[t+1]` içinde değil (6. ve 10. adımdaki iki algılama),
  - kare `guard_steps[t+1]` içinde değil (bir görevli üstüne yürümez).
- BFS katman katman ilerlediği için bulunan ilk kazanma **en az turlu** çözümdür. Ebeveyn bağlarıyla eylem dizisi geri kurulur.
- **3) `naive_route_is_safe`:** başlangıç → hazine → çıkış A* en kısa rotasını hiç beklemeden yürümek güvenli mi? Ana haritada **değil**. Yani harita zamanlama gerektiriyor.
- **Sonuçlar (ana harita):** en kısa rota (görevliler yok sayılınca) **50** hamle. Çözüm **118** tur, **2** bekleme. Oran **2.36** (hedef 1.5–3 aralığıydı). Çözücü ~0.6 saniyede bitiyor.
- **Uçtan uca kanıt:** test, çözümün eylemlerini gerçek bir `GameState`'te tekrar oynatır. Her adımda `last_seen is None` (hiç görülmedi) ve sonunda `WON`. Bu, çözücü ile oyun motorunun **aynı kuralları** uyguladığını kanıtlar.

---

## 11. Deney sonuçları (`docs/figures/summary.md`)

Ana haritada, görevlilerin yürüyebildiği karelerden seçilmiş **300 rastgele, ulaşılabilir başlangıç–hedef çifti**, seed **465**. Optimal maliyet = BFS maliyeti (her adım 1).

| Algoritma | Ort. açılan düğüm | Ort. yol maliyeti | Optimal yol oranı | Ort. maliyet / optimal |
|---|---:|---:|---:|---:|
| A* | 44.9 | 22.29 | %100 | 1.000 |
| Greedy Best-First | 39.2 | 24.62 | %61 | 1.089 |
| BFS | 294.5 | 22.29 | %100 | 1.000 |

Ortalama süreler her çalıştırmada biraz değişir. Hepsi milisaniyenin altında: A* ≈ 0.07 ms, Greedy ≈ 0.06 ms, BFS ≈ 0.34 ms.

**Grafiklerin yorumu:**
1. `nodes_expanded.png`: A*, BFS'ten **6.6 kat** az düğüm açıyor. Greedy en azı açıyor (A*'tan %13 daha az).
2. `nodes_vs_distance.png`: mesafe arttıkça BFS'in açtığı düğüm sayısı hızla büyüyor (uzun yollarda 600'e yakın). A* ve Greedy yavaş büyüyor. Sezgisel aramayı hedefe yönlendiriyor.
3. `path_quality.png`: Greedy çiftlerin **%39'unda** optimalden uzun yol buluyor. En kötü durum optimalin ~1.7 katı. A* ve BFS her zaman optimal.
4. `runtime.png`: hepsi çok hızlı. Fark açılan düğüm sayısıyla orantılı.

**Sonuç cümlesi:** "A* hem optimal hem verimli. Greedy biraz daha az iş yapıyor ama yol kalitesinden ödün veriyor. BFS optimal ama çok iş yapıyor. Bu yüzden tek hedefli yollarda A*, koşul hedefli aramalarda BFS kullanıyoruz."

---

## 12. Ortam türü ve ajan türü (IntelligentAgents.pdf, slayt 14–15)

| Özellik | Bizim oyun | Açıklama |
|---|---|---|
| Observable? | **Kısmen (partially)** | Görevliler oyuncuyu sadece konilerinde görür, bu yüzden belief state var. Oyuncu da gri örtü yüzünden her şeyi görmez. |
| Deterministic? | **Evet** | Rastgelelik yok. Aynı eylemler her zaman aynı sonucu verir (çözücü buna dayanır). |
| Episodic? | **Hayır, sequential** | Her hamle sonraki durumları etkiler. |
| Static? | **Static** | Sıra tabanlı: oyuncu düşünürken dünya bekler. Hiçbir şey tuşa basılmadan değişmez (ekrandaki süre sadece bilgi amaçlı). |
| Discrete? | **Evet** | Kareler, turlar, sonlu eylemler. |
| Single/multi-agent? | **Multi-agent** | Oyuncu ile görevliler rakip (competitive). Görevliler kendi aralarında iş birliği yapar (cooperative): ortak `Knowledge`, farklı arama hedefleri. |
| Known? | **Evet** | Harita ve kurallar biliniyor. |

**Ajan türü (slayt 16–19):** görevliler **model-based** ajanlar (slayt 18: "görmediği kısmın iç durumunu tutar"), bizde bu `last_seen` ve belief. Aynı zamanda **goal-based** (slayt 19: "hedefe ulaşan eylem dizisini aramayla bulur"), bizde A*/BFS ile yol planlama. Utility-based değiller (yollar arasında maliyet dışında bir fayda ölçüsü yok).

---

## 13. Neden minimax / alpha-beta kullanmadık (AdversarialSearchGames.pdf)

- Minimax (slayt 6–7), **iki oyunculu, sıra tabanlı, mükemmel bilgili (fully observable), sıfır toplamlı** oyunlar için (slayt 3). Oyun ağacında MAX ve MIN sırayla oynar.
- Bizde:
  1. **Mükemmel bilgi yok:** görevliler oyuncunun yerini bilmiyor. Oyuncunun konumundan dallanan bir oyun ağacı kuramazlar. Bilinmeyen konumu belief state ile tutmak, derste bu durum için gösterilen yöntem (SearchInComplexEnvs).
  2. **Çok ajan:** 5 görevli + 4 kamera + oyuncu. Bir "ply"daki dallanma görevli hamlelerinin çarpımı (~5^5). Minimax'ın zamanı O(b^m) (slayt 7) ve tur başına bütçemiz 50 ms'nin altında.
  3. **Görevlilerin amacı erişmek:** "oyuncunun karesine ulaş" bir yol bulma problemi. Bunun için A* yeterli ve optimal.
  4. **Oyuncu bir insan:** onu "her zaman en iyi oynayan rakip" olarak modellemek gerekmiyor. Oyunun zorluğu haritadaki zamanlama pencerelerinden geliyor.
- **Alpha-beta** (slayt 10) minimax'ı budayarak hızlandırır. Minimax'ı kullanmadığımız için o da yok.
- **Olası genişletme (sınavda söylenebilir):** oyuncu görüldüğünde yakın mesafede kovalama için küçük derinlikli bir minimax denenebilirdi. Ama görüş olmadan uygulanamaz ve A* kovalamasından belirgin bir kazanç beklemiyoruz.

---

## 14. Testler

Çalıştırma: `uv run pytest -q` → **164 test**, ~2 saniye. UI testleri pencere açmadan (`SDL_VIDEODRIVER=dummy`) çalışır.

| Test dosyası | Ne kanıtlıyor |
|---|---|
| `test_config.py` | ayar değerleri tasarımdakiyle aynı |
| `test_grid.py` | komşu sırası N,E,S,W; harita dışı duvar; görevli `H`'ye girmez |
| `test_mapfile.py` | harita okuma; 16 hatalı harita satır numarasıyla yakalanıyor; bağlantısız duraklar |
| `test_geometry.py` | Bresenham uçları; duvar görüşü keser; açılar; 350→10 = +20; koni kenarı; Öklid menzil |
| `test_vision.py` | 360° r=2 açık odada 13 kare; duvarın arkası görünmez; `H` görüşü kesmez |
| `test_search.py` | A* maliyeti = BFS maliyeti (50 çift); Greedy tuzakta uzun (18 > 16); A* açık odada BFS'ten az düğüm; başlangıç=hedef; yol yok; BFS koşul hedefi; üreteç = fonksiyon; deterministik; `route_loop` |
| `test_belief.py` | PREDICT/UPDATE; işaretler; **değişmez kural** (300 tur rastgele yürüyüş) |
| `test_cameras.py` | göz karesi; tarama sekansı; kırpma; **kuzeye bakan kamera 0/360** |
| `test_alarm.py` | yürüme mesafesi (kuş uçuşu değil); k sınırı; ulaşılamayan atlanır; eşitlik → id |
| `test_guard_ai.py` | en yakın belief karesi; rezervasyon; paylaşma; `H` arkasında belief → `None`; algoritma adı |
| `test_game.py` | 21 kural testi: geçersiz hamle; kazanma; görme → kovalama (alarmsız); 2 kare koşu; **koşarken üstünden geçme = yakalanma**; yan yana durmak yakalanma değil; belief başlangıcı ve büyümesi; **15 tur sonra pes ve rotaya dönüş**; saklanma; açıkta yakalanma; kamera alarmı (2 en yakın koşar, uzaktaki devriyede); kamera takibi ve kaybı; alarmın bitişi; **dar koridorda görevliler kilitlenmeden geçer**; ulaşılamaz belief → pes; sezgi; hayalet mod; olay geçmişi |
| `test_core_is_pygame_free.py` | `core` Pygame içe aktarmıyor |
| `test_solver.py` | zaman çizelgesi; bekleme gereken harita; çözülemeyen harita → `None`; çözüm gerçek oyunda kazanıyor |
| `test_main_map.py` | 40×25, 4–5 görevli, 3–4 kamera, ≥6 `H`; hepsi ulaşılabilir; `H` devriye döngüsünde değil; çözülebilir; zamanlama gerekli (oran 1.5–3); çözüm kazanıyor; tur < 50 ms |
| `test_lab.py` | Lab'da adım adım = tek seferde (3 algoritma); frontier ∩ explored = ∅; algoritma değişince sıfırlama; belief modu |
| `test_compare.py` | çiftler deterministik ve ulaşılabilir; A* = BFS maliyeti; Greedy ≥ optimal; çıktılar yazılıyor |
| `ui/test_assets.py` | sprite yükleme; klasör yoksa çökmeme; döndürme önbelleği ve yönü |
| `ui/test_smoke.py` | pencere çalışıyor; duvar tuşu turu ilerletmiyor; R sıfırlıyor; G; menü; Lab |
| `ui/test_overlays.py` | renk geçişi koyulaşıyor; görevli satırları sadece debug'da; belief sayıları; son 5 olay |
| `test_submission.py` | zip'te gerekli dosyalar var, `.venv`/`dist`/`docs/lectures` yok |

**TDD:** her özellikte önce test yazıldı, başarısız olduğu görüldü, sonra kod yazıldı. Testler küçük, elle çizilmiş haritalar kullanıyor (`tests/maps/` ya da test içinde yazılı haritalar). Böylece her kural tek başına kanıtlanıyor.

---

## 15. Config: hangi sayı neyi değiştirir (`config.py`)

| İsim | Değer | Etkisi |
|---|---|---|
| `GUARD_FOV_DEG` | 90 | görevli konisinin genişliği. Büyürse görevli yanlara da bakar, oyun zorlaşır |
| `GUARD_RANGE` | 5 | görevli görüş menzili (kare) |
| `CAMERA_FOV_DEG` | 60 | kamera konisi (haritada kamera başına değiştirilebilir) |
| `CAMERA_RANGE` | 6 | kamera menzili |
| `PLAYER_RANGE` | 6 | oyuncunun görüşü (360°) |
| `WALK_SPEED` | 1 | `PATROL`, `RETURN` hızı |
| `RUN_SPEED` | 2 | `CHASE`, `SEARCH` hızı |
| `SEARCH_TURNS` | 15 | arayan görevlinin pes etmeden önceki tur sayısı. Koşarak 15 tur = en fazla 30 kare arama, arama ekranda net görülür |
| `SENSE_MARGIN` | 1 | sezgi yarıçapı = menzil + 1 |
| `ALARM_RESPONDERS` | 2 | alarmda çağrılan görevli sayısı |
| `CHASE_ALGORITHM` | `"astar"` | başlangıçta kovalama algoritması (`G` ile değişir) |
| `FOG_SHOWS_LAYOUT` | `True` | örtü altında kat planı soluk görünsün mü |
| `SOLVER_MAX_TURNS` | 300 | çözücünün en fazla bakacağı tur |
| `TILE_SIZE` | 28 | kare başına piksel (pencere 1440 × 700) |
| `PANEL_WIDTH` | 320 | sağ panel genişliği |
| `FPS` | 60 | ekran yenileme |
| `COLORS` | sözlük | bütün renkler tek yerde |

---

## 16. Olası sınav soruları (Türkçe)

### Genel
1. **Oyunun amacı ne?** Kasadaki hazineyi alıp çıkışa görülmeden ve yakalanmadan ulaşmak.
2. **Hangi algoritmaları kullandınız?** A*, Greedy Best-First, BFS ve belief state. Hepsi elle yazıldı.
3. **Hiç hazır kütüphane kullandınız mı?** Algoritmalar için hayır. Sadece pygame-ce (çizim) ve matplotlib (grafik) var.
4. **Oyun neden sıra tabanlı?** Algoritmaların her adımı görülebilsin ve tartışılabilsin diye. Ayrıca durum deterministik olur ve test edilebilir.
5. **Oyun deterministik mi?** Evet, hiç rastgelelik yok. Deneyler sabit seed (465) kullanıyor.

### Arama algoritmaları
6. **A*'ın değerlendirme fonksiyonu ne?** f(n) = g(n) + h(n). g şimdiye kadarki maliyet, h hedefe tahmini maliyet.
7. **Sezgisel fonksiyonunuz ne?** Manhattan mesafesi |dx| + |dy| (slayttaki 8-puzzle h2'si).
8. **Manhattan neden admissible?** 4 yönlü ızgarada her adım tek eksende 1 kare ilerler. En az |dx| + |dy| adım gerekir. Duvarlar yolu sadece uzatır, yani asla fazla tahmin etmez.
9. **Consistent ne demek, sizinki consistent mi?** h(n) ≤ c(n,n') + h(n'). Bir adımda Manhattan en fazla 1 değişiyor ve adım maliyeti 1. Evet.
10. **A*'da hedef testi ne zaman yapılıyor, neden?** Düğüm kuyruktan çıkarken (açılışta). Üretimde yapılsaydı daha pahalı bir yoldan gelen hedefi erken kabul edebilirdik ve optimallik bozulurdu.
11. **BFS'te hedef testi ne zaman?** Üretimde (early goal test). Her adım 1 maliyetli olduğu için ilk üretilen hedef zaten en sığ olandır (slayt 79).
12. **"Stale entry" ne?** heapq'ta öncelik güncellenemez, daha iyi yol bulunca düğüm tekrar eklenir. Eski kayıt çıkınca `closed` içinde olduğu için atlanır.
13. **A*'da eşitlik nasıl bozuluyor?** Öncelik (f, h, sayaç). Aynı f'de hedefe yakın olan, o da aynıysa önce eklenen.
14. **Greedy neden optimal değil?** Sadece h'ye bakar, şimdiye kadarki maliyeti yok sayar. Hedefe yakın görünen ama uzun bir yola sapabilir. Örnek: başlangıçtan hazineye A* 31, Greedy 47.
15. **Greedy her zaman biter mi?** Bizim graph-search sürümümüz evet: `closed` ve "ulaşılan" kümeleri var, sonlu haritada her kare en fazla bir kez açılır.
16. **BFS optimal mi?** Adım maliyeti 1 olduğunda evet. Bizde öyle.
17. **BFS'in zaman ve bellek karmaşıklığı?** Slaytta O(b^d). Bizim ızgarada graph search olarak O(V+E).
18. **A* BFS'ten neden daha az düğüm açıyor?** Sezgisel aramayı hedef yönüne çekiyor. h = 0 olsaydı A* BFS'e (uniform-cost) dönüşürdü.
19. **Arama hedefini neden A* değil BFS seçiyor?** Hedef bir koşul ("en yakın belief karesi"). Tek bir hedef kare yok, bu yüzden A* için sezgisel tanımlanamaz. BFS'te koşulu sağlayan ilk kare en yakın olandır.
20. **Komşu sırası neden önemli?** Sabit N,E,S,W sırası her aramayı deterministik yapar. Eşit maliyetli yollardan hep aynısı seçilir, testler tekrarlanabilir.
21. **"Step generator" ne ve neden?** Her açılışta bir olay veren Python generator. Oyun, Lab ve deneyler aynı kodu çalıştırır. Lab'da gösterilen şey oyunun gerçek algoritmasıdır.
22. **Görevlinin devriye döngüsü nasıl oluşuyor?** `route_loop` ardışık duraklar arasında A* çalıştırıp yolları birleştiriyor (harita yüklenirken bir kez).

### Belief state
23. **Belief state ne?** Oyuncunun olabileceği karelerin kümesi.
24. **Slayttaki ile farkı ne?** Slaytta ajan kendi durumunu bilmiyor. Bizde görevliler oyuncunun konumunu bilmiyor. PREDICT ve UPDATE aynı.
25. **PREDICT ne yapıyor?** Her karenin yürünebilir komşularını ekliyor (oyuncu bir turda en fazla 1 kare yürür). `H` dahil, duvar hariç.
26. **UPDATE ne yapıyor?** Bir görevlinin veya kameranın görüp oyuncuyu görmediği kareleri çıkarıyor.
27. **Değişmez kural ne?** Oyuncu görülmediği sürece gerçek karesi hep belief içinde. Testi 300 turluk rastgele yürüyüş.
28. **Bu kural ne zaman bozulur?** Sadece oyuncu gizliyken, bilerek. Görevliler dolaba bakıp kareyi boş sanar.
29. **Belief ne zaman başlar, ne zaman biter?** Oyuncu kaybolunca ve biri kovalıyor ya da arıyorsa `{last_seen}` ile başlar. Oyuncu görülünce silinir. Kimse aramıyorsa tur sonunda silinir.
30. **İki görevli aynı kareyi mi arıyor?** Hayır. Diğer arayanların hedefleri rezerve, BFS onları atlar. Boş kare kalmazsa paylaşabilirler.
31. **Belief sadece saklanma yerlerinin arkasında kalırsa?** BFS ulaşamaz, `choose_search_target` `None` döner, görevli pes edip döner. Çökme yok, testli.

### Oyun kuralları
32. **Görevli 2 kare koşarken oyuncunun üstünden atlayabilir mi?** Hayır. Her tek adımdan sonra yakalama kontrolü var. Testi: `test_running_guard_cannot_jump_over_player`.
33. **İki görevli dar koridorda karşılaşırsa?** Aynı kareyi paylaşabilirler. Böylece kilitlenme olmaz, testli.
34. **Geçersiz hamle?** `step` `False` döner, tur ilerlemez, UI hiçbir şey yapmaz.
35. **Görevli gördüğünde alarm çalar mı?** Hayır, sadece kameralar alarm verir. Gören görevli tek başına kovalar.
36. **Alarmda kim gelir?** Alarm noktasından tek BFS ile yürüme mesafesine göre en yakın 2 görevli.
37. **Kamera 360° döner mi?** Hayır. Tarama sınırları bakış yönüne göre [-90, 90] içinde. Oyuncuyu sınırlar içinde takip eder.
38. **Kuzeye bakan kamera neden özel?** 270° bakıyor. Hedef açılar 0/360 sınırını geçiyor. `signed_angle_diff` farkı −180..180 aralığına çevirerek doğru dönüyor.
39. **Görüş algoritması hangisi?** Arama değil geometri: koni + Öklid menzil + Bresenham görüş hattı.
40. **Sezgi (sensing) ne?** Görmediğin ama yakın (menzil + 1) gözlemciler parlar. Oyuncu görülmeden önce uyarılır.

### Mimari, harita, test
41. **`core` neden Pygame kullanmıyor?** Testler, çözücü ve deneyler pencere olmadan çalışsın, çizim kodu kuralları değiştiremesin diye. Bir test bunu zorunlu kılıyor.
42. **Haritanın çözülebilir olduğunu nasıl biliyorsunuz?** Çözücü (BFS) 118 turluk bir çözüm buluyor. Test bu çözümü gerçek oyunda oynatıp kazanıyor.
43. **Çözücü neden doğru çalışıyor?** Oyuncu görülmezse dünya oyuncudan bağımsız. Önce zaman çizelgesi kaydediliyor, sonra (tur, konum, hazine, gizli) üzerinde BFS yapılıyor.
44. **Harita neden "zor"?** En kısa rotayı beklemeden yürümek güvenli değil. Çözüm en kısa rotanın 2.36 katı.
45. **Koridorlar neden 2 kare?** Kameranın göz karesi hep görünür. 1 karelik koridorda kamera yolu tamamen kapatırdı.
46. **Deney nasıl yapıldı?** 300 rastgele ulaşılabilir çift, seed 465, üç algoritma. Açılan düğüm, maliyet ve süre ölçüldü.
47. **Deneyin ana sonucu?** A* BFS'ten 6.6 kat az düğüm açıyor ve optimal. Greedy %13 daha az açıyor ama %39 çiftte optimal değil.
48. **Ortam türü ne?** Kısmen gözlemlenebilir, deterministik, sequential, static, discrete, multi-agent, known.

---

## 17. English Q&A

1. **What is the game?** A turn-based stealth game: steal the treasure from the vault and reach the exit without being caught.
2. **Which algorithms does it use?** A\*, Greedy Best-First Search, BFS and a belief state, all hand-written.
3. **Where is A\* used?** Chasing (default), returning to the patrol route, walking to a search target, and building patrol loops.
4. **What heuristic do you use and why is it admissible?** Manhattan distance. On a 4-connected grid with unit step cost you need at least |dx| + |dy| steps; walls only make paths longer, so it never overestimates.
5. **Is it consistent?** Yes. It changes by at most 1 per step and each step costs 1, so h(n) ≤ c(n,n') + h(n').
6. **When does A\* test for the goal?** When a node is popped (expanded). That keeps A\* optimal.
7. **Why does BFS test for the goal when a node is generated?** With unit step costs the first time a goal is generated it is already at minimum depth (slide 79 of Searching.pdf).
8. **Why is Greedy not optimal?** It orders nodes only by h and ignores the cost so far. On our map, start → treasure: A\* 31 steps, Greedy 47.
9. **Why BFS for choosing a search target?** The goal is a condition ("nearest belief tile not taken by another guard"), not one known tile, so A\* has no single goal for its heuristic. BFS expands by walking distance, so the first tile that satisfies the condition is the nearest.
10. **How are alarm responders chosen?** One BFS from the alarm point over guard-walkable tiles. The order in which it reaches the guards is their walking-distance order; ties are broken by id; unreachable guards are skipped.
11. **What is the belief state?** The set of tiles where the player might be, kept by the guard team after it loses sight of the player.
12. **What do PREDICT and UPDATE do?** PREDICT adds every walkable neighbour (the player moved at most one tile). UPDATE removes every tile that an observer sees without the player in it.
13. **What is the belief invariant?** While the player is unseen, the player's real tile is always in the belief, except when the player is hidden, on purpose.
14. **How does hiding fool the guards?** A hidden player is never detected, so a guard that looks at the hiding tile removes it from the belief.
15. **Can a running guard jump over the player?** No. Capture is checked after every single step of its 2-tile move.
16. **Is vision a search algorithm?** No. It is geometry: a cone test, Euclidean range and a Bresenham line of sight.
17. **Why is the core free of pygame?** So that all rules, the solver and the experiments run and are tested without a window. A test enforces it.
18. **How do you prove the map is solvable?** If the player is never seen, the world does not depend on the player. We record it once in ghost mode and run BFS over (turn, position, treasure, hidden). The 118-turn solution, replayed in the real game, wins.
19. **What did the experiment show?** Over 300 pairs: A\* expands 44.9 nodes on average, Greedy 39.2, BFS 294.5. A\* and BFS are always optimal; Greedy's path is longer than optimal in 39% of the pairs.
20. **Why not minimax?** Minimax needs a two-player, perfect-information game tree. The guards do not know where the player is (partially observable), there are many agents, and catching the player is a path-finding goal that A\* solves.
21. **What kind of environment is it?** Partially observable, deterministic, sequential, static, discrete, multi-agent, known.
22. **What kind of agents are the guards?** Model-based (they keep the last-seen position and the belief) and goal-based (they search for paths to a goal).
23. **Why are the searches written as generators?** One implementation serves the game, the step-by-step Lab and the experiments, so what we show is the real code.
24. **What happens on an illegal move?** `step()` returns False, nothing changes and the turn does not advance.

---

## 18. Bilinen sınırlamalar ve "neden böyle yaptık" kararları

**Tasarımda açıkça yazmayan, bizim verdiğimiz kararlar** (ayrıntılar `docs/progress.md` içinde):
1. **Belief başlangıcında hemen PREDICT.** Oyuncu 6. adımda kaybolduysa son görülme konumu hareketten öncedir. Sadece `{last_seen}` ile başlasaydık, aynı algılamadaki UPDATE o kareyi (görevli hâlâ bakıyor) silerdi. Belief boş kalır, görevli hemen pes ederdi. Oysa oyuncu bir kare ötede. Değişmez kuralı korumak için o hamle için bir PREDICT uyguluyoruz.
2. **Alarm görevlisi hâlâ devriyedeyken kamera oyuncuyu kaybederse** görevli doğrudan SEARCH'e geçer ("son görülme konumuna git ve ara", tasarım 3.8).
3. **Tur sonunda belief ve son görülme konumu** sadece kimse kovalamıyor/aramıyorsa, alarm görevlisi kalmadıysa ve oyuncu şu an görülmüyorsa silinir. Yoksa 10. adımdaki bir kamera görüşü görevliler harekete geçmeden unutulurdu.
4. **Bir takım arkadaşı oyuncuyu görüyorsa** arayan görevli o konuma yönelir (oyuncu görülürken belief `None`).
5. **"gN spotted the player" olayı** görevli kovalamaya başladığında yazılır.
6. **Alarmda eşitlik:** aynı yürüme mesafesindeki görevliler id sırasına göre (BFS aynı derinlikteki kareleri N,E,S,W sırasıyla açar, id sırasıyla değil).
7. **Koridorlar 2 kare** (kamera göz karesi yüzünden, Bölüm 10).
8. **Ekran görüntüleri gerçek oyun konumları** (beam search ile bulundu, durum elle değiştirilmedi).

**Sınırlamalar:**
- Tek harita, tek zorluk, ses yok (tasarımda bilerek kapsam dışı).
- Görevliler sadece son görülme konumunu ve belief'i biliyor. Oyuncunun nereye gideceğini tahmin etmiyorlar (minimax yok, Bölüm 13).
- Görevliler bir turda karar verirken 6. adımdaki algılamayı kullanır. Bir önceki turun sonunda görülen ama sonra görüşten çıkan oyuncuya tepki vermezler (kovalayan biri yoksa).
- Bresenham çizgisi simetrik değil: a→b ve b→a farklı kareler üzerinden geçebilir. Görüş her zaman gözlemciden hedefe hesaplandığı için tutarlı.
- Kenney sprite'ları sadece `assets/sprites/` doluysa kullanılır. Yoksa oyun şekillerle çizilir.

---

## 19. Sözlük

| Türkçe | İngilizce | Kısa açıklama |
|---|---|---|
| sıra tabanlı | turn-based | her tuş bir tur |
| görevli | guard | oyuncuyu arayan ajan |
| devriye | patrol | görevlinin sabit döngüsü |
| kovalama | chase | görülen oyuncuya koşma |
| arama | search | kaybedilen oyuncuyu belief ile arama |
| dönüş | return | rotaya geri yürüme |
| kasa | vault | hazinenin olduğu oda |
| saklanma yeri | hiding spot | `H` karesi |
| açıkta | exposed | `H`'ye girerken görülmüş oyuncu |
| gri örtü | fog | oyuncunun görmediği alan |
| sezgi | sensing | yakındaki görünmeyen gözlemcinin uyarısı |
| görüş konisi | vision cone | fov açısı + menzil |
| görüş hattı | line of sight | arada duvar olmaması |
| inanç durumu | belief state | oyuncunun olası kareleri |
| tahmin | PREDICT | komşuları ekle |
| güncelleme | UPDATE | görülen boş kareleri çıkar |
| değişmez kural | invariant | her zaman doğru kalan koşul |
| sınır (kümesi) | frontier | açılmayı bekleyen düğümler |
| açılan düğüm | expanded node | kuyruktan çıkarılıp komşuları üretilen düğüm |
| açılış sırası | expansion order | düğümlerin açıldığı sıra (ziyaret sırası) |
| sezgisel fonksiyon | heuristic | hedefe tahmini maliyet h(n) |
| kabul edilebilir | admissible | asla fazla tahmin etmeyen h |
| tutarlı | consistent | h(n) ≤ c(n,n') + h(n') |
| optimal | optimal / cost-optimal | en düşük maliyetli yolu bulan |
| tam | complete | çözüm varsa bulan |
| erken hedef testi | early goal test | hedefi üretimde test etmek (BFS) |
| bayat kayıt | stale entry | kuyrukta kalan eski, daha pahalı kayıt |
| öncelik kuyruğu | priority queue | heapq, en küçük önce çıkar |
| FIFO kuyruk | FIFO queue | ilk giren ilk çıkar (BFS) |
| adım üreteci | step generator | her açılışta bir olay veren generator |
| çözücü | solver | haritanın çözümünü bulan BFS |
| zaman çizelgesi | timeline | hayalet modda kaydedilen dünya |
| hayalet mod | ghost mode | oyuncunun asla görülmediği simülasyon |
| deterministik | deterministic | aynı girdi → aynı sonuç |
| kısmen gözlemlenebilir | partially observable | ajan her şeyi göremez |
| sahne | scene | menü, oyun, Lab ekranları |
| başsız (pencere yok) | headless | ekran açmadan çalıştırma |
