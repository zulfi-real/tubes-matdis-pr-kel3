# Analisis Kemacetan Akses Pelabuhan Tanjung Priok dengan Graph Algorithms

> **Status: work in progress.** Project ini masih dikerjakan bersama oleh tim, jadi isi dan struktur repository bisa berubah.

Tugas besar Matematika Diskrit (kelompok 3) ini memodelkan kemacetan akses Pelabuhan Tanjung Priok pada April 2025 sebagai graph atau flow network, lalu menganalisisnya dengan algoritma graph untuk membandingkan beberapa skenario penanganan kemacetan.

## Latar Belakang

Pada 16-18 April 2025, meningkatnya aktivitas bongkar muat di Pelabuhan Tanjung Priok menyebabkan antrean truk mengular di jalan akses dan jalan tol sekitarnya. Dampaknya meluas sampai ambulans ikut terjebak, dan seorang petugas medis terpaksa mendorong pasien sejauh 500-700 meter ke RSUD Koja. Skenario kasus mengacu pada liputan KOMPAS TV, [Ambulans Terjebak Macet, Inilah Cerita Petugas Medis Dorong Pasien di Tengah Macet Priok](https://www.youtube.com/watch?v=teeHTybXUEc).

Project ini mencoba merepresentasikan jaringan jalan sebagai graph, di mana node adalah titik atau lokasi dan edge adalah ruas jalan. Dari graph tersebut kami menganalisis kapasitas dan arus kendaraan, lalu membandingkan beberapa skenario kebijakan seperti penambahan jalan, perubahan kapasitas gerbang, penutupan jalan, dan contraflow. Kami juga meninjau arus kendaraan darurat menuju rumah sakit.

## Model

Kasus dimodelkan dalam dua graph berukuran 20 node yang didefinisikan di file YAML pada folder `cases/scenarios/`. Setiap node punya `id`, `label`, dan `pos` untuk visualisasi. Setiap edge punya dua atribut: `weight` berupa jarak dalam kilometer yang dipakai untuk MST, dan `capacity` berupa kapasitas yang dipakai untuk max flow. Edge dengan `weight` 0 adalah edge virtual yang bukan jalan fisik, sedangkan edge dengan `capacity` 0 adalah jalan yang ada tetapi tidak dilewati arus pada kondisi dasar. Bagian `execution_plan` menyimpan node awal, node tujuan, algoritma, dan daftar event `DYNAMIC_EDGE_CAPACITY` yang mengubah kapasitas edge secara kumulatif.

### Model A: arus truk menuju NPCT1

Model A (`case_29_macet_priok_truk.yaml`) menghitung arus truk per hari dari sumber semu menuju gerbang NPCT1. Graph-nya terdiri dari 9 node asli dan 11 node tambahan berupa koridor pengumpan, simpang arteri, depo kontainer, dan gerbang penyangga. Truk mencapai gerbang lewat tiga koridor: koridor tol (Simpang Susun Cikunir, Tol JORR atau Tol Layang MBZ, Tol ATP, lalu akses tol pelabuhan), koridor arteri Yos Sudarso (Tol Wiyoto Wiyono dan Depo Cakung menuju Simpang Plumpang, Jl. Yos Sudarso, lalu Pos 9), dan koridor timur (Tol JTCC dan Depo Marunda menuju Jl. Cilincing, Simpang Jampea, lalu Buffer Area Kalibaru).

Volume truk saat kejadian diambil sebesar 4.000 per hari dari Pelindo via detikFinance (17 April 2025), sedangkan rata-rata harian normal NPCT1 adalah 2.500 per hari. Pemprov DKI melalui Kompas.com (19 April 2025) menyebut angka yang jauh lebih besar, yaitu sekitar 7.000 truk per hari. Karena kedua angka ini berbeda, keduanya diuji sebagai `supply_scenarios`: S4 (4.000) sebagai dasar model dan S7 (7.000) sebagai batas atas.

Ada delapan skenario independen yang masing-masing dihitung dari kondisi dasar. K1 adalah kondisi saat kemacetan tanpa perubahan. K2 menambah jalan NPEA (kapasitas 500) dan K3 memperbesar gerbang NPCT1 menjadi 4.000, sedangkan K4 menggabungkan keduanya. K5 sampai K8 memakai gerbang 4.000 dengan satu gangguan atau perbaikan tambahan: K5 menutup Jl. Yos Sudarso menuju Pos 9, K6 membuka contraflow di ruas yang sama dengan kapasitas 2.400, K7 membuat Tol JORR menuju Tol ATP macet total, dan K8 membuat Tol MBZ menuju akses tol macet total.

Selain itu ada alur cerita kumulatif di `execution_plan` yang menjalankan lima event berurutan, dengan tiap event menimpa kapasitas sebelumnya: jalan NPEA dibuka, gerbang NPCT1 diperbesar, Jl. Yos Sudarso ditutup, contraflow dibuka, lalu Tol JORR macet. Perkiraan max flow setelah tiap event berdasarkan komentar di file YAML adalah 2.500, 4.000, 2.500, 4.000, dan 4.000 truk per hari. Angka ini masih perkiraan dan belum diganti dengan hasil run yang sebenarnya.

### Model B: jalur ambulans menuju RSUD Koja

Model B (`case_30_jalan_darurat_ambulans.yaml`) menghitung arus kendaraan darurat per jam dari lokasi ambulans di Priok menuju RSUD Koja. Graph-nya terdiri dari 6 node asli dan 14 node tambahan berupa ruas dan simpang nyata sepanjang empat koridor. Tiga koridor pertama, yaitu Jl. Yos Sudarso, Jl. Cilincing, dan akses tol umum, masing-masing punya satu titik macet yang membatasi arus menjadi 2, 2, dan 3 kendaraan per jam. Koridor keempat adalah jalan darurat di tol yang awalnya berkapasitas 0 karena belum dibuka.

Model ini punya satu event: jalan darurat dibuka sehingga kapasitasnya naik dari 0 menjadi 10 per jam. Dengan begitu perkiraan max flow naik dari 7 menjadi 17 kendaraan per jam, dan selisih inilah yang menunjukkan manfaat jalan darurat bagi ambulans.

## Algoritma

Untuk maximum flow, project ini menyediakan tiga algoritma di folder `algorithms/maxflow/`. Edmonds-Karp (`edmonds_karp.py`) adalah Ford-Fulkerson dengan BFS dan menjadi baseline atau "max flow biasa". Dinic (`dinic.py`) membangun level graph lalu mencari blocking flow, dan Push-Relabel (`push_relabel.py`) memakai pendekatan preflow-push dengan operasi push dan relabel. Ketiganya menerima daftar edge berarah `(u, v, kapasitas)` dan mengembalikan `MaxFlowResult` yang berisi nilai aliran maksimum, aliran per edge, serta minimum cut (`source_side` dan `cut_edges`). Setiap langkah bisa dicatat lewat callback `log(action, narrative, **data)` sehingga jalannya algoritma (augmentasi, level graph, push, relabel) dapat dijelaskan langkah demi langkah. Event `DYNAMIC_EDGE_CAPACITY` ditangani oleh adapter, yang lalu menghitung ulang aliran maksimum.

Untuk Minimum Spanning Tree, folder `algorithms/spanning_tree/` menyediakan Kruskal dan Prim, keduanya di `mst_core.py`. Kruskal mengurutkan edge dari jarak terpendek dan menolak edge yang membentuk siklus dengan Union-Find, sedangkan Prim membangun tree dari node awal dengan priority queue. Edge diperlakukan sebagai tak berarah berdasarkan `weight`, dan edge dengan `weight` kurang dari atau sama dengan 0 dianggap virtual (misalnya "Sumber" dan "Volume truk" pada model max flow) sehingga dilewati. Hasilnya berupa `MSTResult` yang berisi edge terpilih, total jarak, dan edge yang ditolak. Event `DYNAMIC_EDGE_WEIGHT` ditangani oleh adapter, yang lalu menghitung ulang MST.

## Sumber Data dan Asumsi

Angka yang berasal dari pemberitaan adalah volume truk saat kejadian (4.000 per hari), rata-rata harian normal NPCT1 (2.500 per hari), batas atas dari Pemprov DKI (sekitar 7.000 per hari), dan jarak dorong pasien (500-700 meter). Semua kapasitas dan jarak lainnya merupakan asumsi ilustratif yang perlu diganti dengan data resmi (PKJI, HCM, Dishub, atau Jasa Marga) sebelum dipakai dalam laporan. Karena itu, hasil project ini bersifat ilustratif untuk keperluan pembelajaran dan bukan prediksi lalu lintas yang sebenarnya.

## Struktur Project

tubes-matdis-pr-kel3/
├── algorithms/
│   ├── maxflow/
│   │   ├── maxflow_core.py      # inti Edmonds-Karp dan Dinic, MaxFlowResult, min-cut (pure Python)
│   │   ├── edmonds_karp.py      # Edmonds-Karp, didaftarkan ke AlgorithmRegistry
│   │   ├── dinic.py             # Dinic, didaftarkan ke AlgorithmRegistry
│   │   ├── push_relabel.py      # Push-Relabel (bisa dijalankan sendiri untuk demo)
│   │   └── _flow_adapter.py     # adapter ke kerangka template (BaseGraphAlgorithm)
│   ├── spanning_tree/
│   │   ├── mst_core.py          # inti Kruskal dan Prim, MSTResult (pure Python)
│   │   └── kruskal_mst.py       # adapter template untuk Kruskal dan Prim
│   └── registry.py              # AlgorithmRegistry (bawaan template)
├── core/                        # kerangka template (BaseGraphAlgorithm, dll.)
├── cases/
│   └── scenarios/
│       ├── case_29_macet_priok_truk.yaml
│       └── case_30_jalan_darurat_ambulans.yaml
├── scripts/
│   ├── run_priok.py             # menjalankan skenario
│   └── plot_priok.py            # membuat visualisasi graph / hasil
├── tests/                       # test hasil perhitungan
└── README.md

## Referensi

- KOMPAS TV, "Ambulans Terjebak Macet, Inilah Cerita Petugas Medis Dorong Pasien di Tengah Macet Priok", 19 April 2025. https://www.youtube.com/watch?v=teeHTybXUEc
- Pelindo via detikFinance, 17 April 2025 (volume truk 4.000 per hari).
- Pemprov DKI / Kadishub via Kompas.com, 19 April 2025 (sekitar 7.000 truk per hari di NPCT1).
