<?php
// Memulai session
session_start();

// Cek apakah pengguna sudah login dan rolenya adalah 'customer'
// Jika tidak, arahkan ke halaman login
if (!isset($_SESSION["loggedin"]) || $_SESSION["loggedin"] !== true || $_SESSION["role"] !== 'customer') {
    header("location: ../login.php");
    exit;
}

// Memuat file konfigurasi database dan helper
require_once '../config.php';

// Hitung notifikasi yang belum dibaca
$unread_notifications = 0;
$user_id_for_notif = $_SESSION['id'] ?? 0;
if ($user_id_for_notif > 0) {
    $stmt_notif = $mysqli->prepare("SELECT COUNT(*) FROM notifikasi WHERE user_id = ? AND is_read = 0");
    $stmt_notif->bind_param("i", $user_id_for_notif);
    $stmt_notif->execute();
    $stmt_notif->bind_result($unread_notifications);
    $stmt_notif->fetch();
    $stmt_notif->close();
}

$page_title = 'Cari Tiket Bus';

// Helper function untuk format mata uang Rupiah (jika belum ada)
function format_rupiah($number) {
    return 'Rp ' . number_format($number, 0, ',', '.');
}

// Helper function untuk format tanggal ke format Indonesia
function format_tanggal_indonesia($date_string) {
    // Menggunakan IntlDateFormatter sebagai pengganti strftime() yang sudah deprecated
    // Pastikan ekstensi 'intl' aktif di php.ini Anda (biasanya sudah aktif di Laragon)
    if (!class_exists('IntlDateFormatter')) {
        // Fallback jika ekstensi intl tidak tersedia
        return date('d F Y', strtotime($date_string));
    }

    $formatter = new IntlDateFormatter(
        'id_ID', // Locale untuk Bahasa Indonesia
        IntlDateFormatter::LONG, // Format tanggal: 12 Desember 2025
        IntlDateFormatter::NONE,  // Format waktu: tidak ditampilkan
        'Asia/Jakarta' // Timezone
    );

    return $formatter->format(strtotime($date_string));
}

// --- AMBIL DATA DINAMIS DARI DATABASE ---

// Data untuk dropdown pencarian
$terminal_asal_list = [];
$terminal_tujuan_list = [];
$tipe_bus_list = [];

try {
    $res_asal = $mysqli->query("SELECT DISTINCT terminal_asal FROM rute WHERE status = 'Aktif' ORDER BY terminal_asal ASC");
    if ($res_asal) $terminal_asal_list = $res_asal->fetch_all(MYSQLI_ASSOC);

    $res_tujuan = $mysqli->query("SELECT DISTINCT terminal_tujuan FROM rute WHERE status = 'Aktif' ORDER BY terminal_tujuan ASC");
    if ($res_tujuan) $terminal_tujuan_list = $res_tujuan->fetch_all(MYSQLI_ASSOC);

    $res_tipe = $mysqli->query("SELECT DISTINCT tipe_bus FROM bus ORDER BY tipe_bus ASC");
    if ($res_tipe) $tipe_bus_list = $res_tipe->fetch_all(MYSQLI_ASSOC);
} catch (Exception $e) {
    // Abaikan jika tabel belum ada, dropdown akan kosong
}

// --- AMBIL DATA REKOMENDASI (JIKA TIDAK ADA PENCARIAN) ---
$rekomendasi_list = [];
if (!isset($_GET['asal'])) {
    try {
        $query_rek = "SELECT 
                        j.id AS jadwal_id,
                        j.waktu_berangkat,
                        j.harga,
                        b.nama_bus,
                        b.tipe_bus,
                        j.rute_asal,
                        j.rute_tujuan
                      FROM jadwal j
                      JOIN bus b ON j.bus_id = b.id
                      WHERE j.waktu_berangkat >= NOW()
                      ORDER BY RAND()
                      LIMIT 3";
        $res_rek = $mysqli->query($query_rek);
        if ($res_rek) {
            $rekomendasi_list = $res_rek->fetch_all(MYSQLI_ASSOC);
        }
    } catch (Exception $e) {
        // Silent fail jika terjadi error database
    }
}

// --- LOGIKA PENCARIAN JADWAL ---
$search_performed = isset($_GET['asal']) && isset($_GET['tujuan']);
$hasil_pencarian = [];

// Ambil nilai dari GET request dengan nilai default
$asal_terpilih = $_GET['asal'] ?? null;
$tujuan_terpilih = $_GET['tujuan'] ?? null;
$tanggal_terpilih = $_GET['tanggal'] ?? date('Y-m-d');
$tipe_terpilih = $_GET['tipe'] ?? 'semua';

if ($search_performed) {
    $query = "SELECT 
                j.id AS jadwal_id,
                j.waktu_berangkat,
                j.waktu_tiba,
                j.harga,
                b.nama_bus,
                b.tipe_bus,
                j.rute_asal AS terminal_asal,
                j.rute_tujuan AS terminal_tujuan
              FROM jadwal j
              JOIN bus b ON j.bus_id = b.id
              WHERE j.rute_asal = ? 
                AND j.rute_tujuan = ? 
                AND DATE(j.waktu_berangkat) = ?";

    $params = [$asal_terpilih, $tujuan_terpilih, $tanggal_terpilih];
    $types = "sss";

    if ($tipe_terpilih !== 'semua') {
        $query .= " AND b.tipe_bus = ?";
        $params[] = $tipe_terpilih;
        $types .= "s";
    }

    $query .= " ORDER BY j.waktu_berangkat ASC";

    $stmt = $mysqli->prepare($query);
    $stmt->bind_param($types, ...$params);
    $stmt->execute();
    $result = $stmt->get_result();
    if ($result) {
        $hasil_pencarian = $result->fetch_all(MYSQLI_ASSOC);
    }
    $stmt->close();
}

?>
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title><?php echo isset($page_title) ? htmlspecialchars($page_title) : 'Aplikasi Tiket Bus'; ?></title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script defer src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    <style>
        [x-cloak] { display: none !important; }
        .hero-bg {
            background-image: linear-gradient(to right, rgba(0, 82, 156, 0.8), rgba(0, 123, 255, 0.7)), url('https://images.unsplash.com/photo-1570125909232-eb263c186902?q=80&w=2070&auto=format&fit=crop');
            background-size: cover;
            background-position: center;
        }
    </style>
</head>
<body class="bg-gray-50 font-sans" x-data="{ sidebarOpen: false }" @keydown.escape.window="sidebarOpen = false">

    <!-- Header / Navbar -->
    <header class="bg-white shadow-md sticky top-0 z-20">
        <nav class="container mx-auto px-6 py-4">
            <div class="flex items-center justify-between">
                <div class="flex items-center space-x-4">
                    <!-- Hamburger Menu Button -->
                    <button @click="sidebarOpen = true" class="text-gray-600 hover:text-blue-600 focus:outline-none">
                        <svg class="h-6 w-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16m-7 6h7"></path></svg>
                    </button>
                    <a href="index.php" class="text-2xl font-bold text-blue-600">BusKita</a>
                </div>
                <div class="flex items-center">
                    <span class="text-gray-700 font-medium">Halo, <?php echo htmlspecialchars($_SESSION["nama"]); ?></span>
                </div>
            </div>
        </nav>
    </header>

    <!-- Sidebar -->
    <div x-show="sidebarOpen" 
         x-transition:enter="transition ease-in-out duration-300"
         x-transition:enter-start="opacity-0"
         x-transition:enter-end="opacity-100"
         x-transition:leave="transition ease-in-out duration-300"
         x-transition:leave-start="opacity-100"
         x-transition:leave-end="opacity-0"
         class="fixed inset-0 bg-black bg-opacity-50 z-30" @click="sidebarOpen = false" x-cloak>
    </div>
    <aside x-show="sidebarOpen"
           x-transition:enter="transition ease-in-out duration-300 transform"
           x-transition:enter-start="-translate-x-full"
           x-transition:enter-end="translate-x-0"
           x-transition:leave="transition ease-in-out duration-300 transform"
           x-transition:leave-start="translate-x-0"
           x-transition:leave-end="-translate-x-full"
           class="fixed top-0 left-0 h-full w-80 bg-white shadow-2xl z-50 overflow-y-auto" x-cloak>
        
        <!-- Sidebar Header with Profile -->
        <div class="bg-gradient-to-r from-blue-600 to-blue-800 p-6 text-white">
            <div class="flex justify-between items-start mb-6">
                <h2 class="text-xl font-bold tracking-wide">Menu</h2>
                <button @click="sidebarOpen = false" class="text-blue-200 hover:text-white transition-colors focus:outline-none">
                    <i class="fa-solid fa-xmark text-2xl"></i>
                </button>
            </div>
            <div class="flex items-center space-x-4">
                <div class="bg-white p-0.5 rounded-full">
                    <img src="https://ui-avatars.com/api/?name=<?php echo urlencode($_SESSION['nama']); ?>&background=random&size=128" alt="Avatar" class="w-12 h-12 rounded-full">
                </div>
                <div>
                    <p class="font-bold text-lg leading-tight"><?php echo htmlspecialchars($_SESSION['nama']); ?></p>
                    <p class="text-xs text-blue-200 mt-1">Pelanggan Setia</p>
                </div>
            </div>
        </div>

        <!-- Navigation Links -->
        <nav class="p-4 space-y-2">
            <a href="profil.php" class="flex items-center p-3 rounded-xl text-gray-700 hover:bg-blue-50 hover:text-blue-600 transition-all group">
                <div class="w-8 h-8 rounded-lg bg-gray-100 text-gray-500 flex items-center justify-center mr-3 group-hover:bg-blue-100 group-hover:text-blue-600 transition-colors">
                    <i class="fa-solid fa-user"></i>
                </div>
                <span class="font-medium">Profil Saya</span>
            </a>
            <a href="notifikasi.php" class="flex items-center justify-between p-3 rounded-xl text-gray-700 hover:bg-blue-50 hover:text-blue-600 transition-all group">
                <div class="flex items-center">
                    <div class="w-8 h-8 rounded-lg bg-gray-100 text-gray-500 flex items-center justify-center mr-3 group-hover:bg-blue-100 group-hover:text-blue-600 transition-colors">
                        <i class="fa-solid fa-bell"></i>
                    </div>
                    <span class="font-medium">Notifikasi</span>
                </div>
                <?php if ($unread_notifications > 0): ?>
                    <span class="bg-red-500 text-white text-xs font-bold rounded-full h-5 w-5 flex items-center justify-center">
                        <?php echo $unread_notifications; ?>
                    </span>
                <?php endif; ?>
            </a>
            <a href="riwayat.php" class="flex items-center p-3 rounded-xl text-gray-700 hover:bg-blue-50 hover:text-blue-600 transition-all group">
                <div class="w-8 h-8 rounded-lg bg-gray-100 text-gray-500 flex items-center justify-center mr-3 group-hover:bg-blue-100 group-hover:text-blue-600 transition-colors">
                    <i class="fa-solid fa-clock-rotate-left"></i>
                </div>
                <span class="font-medium">Riwayat Pemesanan</span>
            </a>
            <a href="chat.php" class="flex items-center p-3 rounded-xl text-gray-700 hover:bg-blue-50 hover:text-blue-600 transition-all group">
                <div class="w-8 h-8 rounded-lg bg-gray-100 text-gray-500 flex items-center justify-center mr-3 group-hover:bg-blue-100 group-hover:text-blue-600 transition-colors">
                    <i class="fa-solid fa-headset"></i>
                </div>
                <span class="font-medium">Live Chat</span>
            </a>
            
            <div class="border-t border-gray-100 my-4 pt-4">
                <a href="../logout.php" class="flex items-center p-3 rounded-xl text-red-600 hover:bg-red-50 hover:text-red-700 transition-all group">
                    <div class="w-8 h-8 rounded-lg bg-red-50 text-red-500 flex items-center justify-center mr-3 group-hover:bg-red-100 group-hover:text-red-600 transition-colors">
                        <i class="fa-solid fa-right-from-bracket"></i>
                    </div>
                    <span class="font-medium">Keluar</span>
                </a>
            </div>
        </nav>
    </aside>

    <!-- Main Content -->
    <main>
        <!-- Hero Section -->
        <section class="hero-bg text-white py-20 px-6">
            <div class="container mx-auto text-center">
                <h1 class="text-4xl md:text-5xl font-extrabold leading-tight mb-4">Perjalanan Aman & Nyaman</h1>
                <p class="text-lg md:text-xl text-blue-100 mb-8 max-w-3xl mx-auto">Pesan tiket bus Anda sekarang dengan mudah dan cepat melalui BusKita.</p>
            </div>
        </section>

        <!-- Form Pencarian -->
        <div class="container mx-auto px-6 -mt-16 relative z-10">
            <div class="bg-white p-6 rounded-xl shadow-2xl border border-gray-100">
                <form action="index.php" method="GET" class="grid grid-cols-1 md:grid-cols-5 gap-4 items-end">
                    <div>
                        <label for="asal" class="block text-sm font-medium text-gray-700">Terminal Asal</label>
                        <select id="asal" name="asal" class="mt-1 block w-full py-2.5 px-3 border border-gray-300 bg-white rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm" required>
                            <option value="">Pilih Asal</option>
                            <?php foreach ($terminal_asal_list as $terminal) : ?>
                                <option value="<?php echo htmlspecialchars($terminal['terminal_asal']); ?>" <?php echo ($asal_terpilih == $terminal['terminal_asal']) ? 'selected' : ''; ?>>
                                    <?php echo htmlspecialchars($terminal['terminal_asal']); ?>
                                </option>
                            <?php endforeach; ?>
                        </select>
                    </div>
                    <div>
                        <label for="tujuan" class="block text-sm font-medium text-gray-700">Terminal Tujuan</label>
                        <select id="tujuan" name="tujuan" class="mt-1 block w-full py-2.5 px-3 border border-gray-300 bg-white rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm" required>
                            <option value="">Pilih Tujuan</option>
                             <?php foreach ($terminal_tujuan_list as $terminal) : ?>
                                <option value="<?php echo htmlspecialchars($terminal['terminal_tujuan']); ?>" <?php echo ($tujuan_terpilih == $terminal['terminal_tujuan']) ? 'selected' : ''; ?>>
                                    <?php echo htmlspecialchars($terminal['terminal_tujuan']); ?>
                                </option>
                            <?php endforeach; ?>
                        </select>
                    </div>
                    <div>
                        <label for="tipe" class="block text-sm font-medium text-gray-700">Tipe Bus</label>
                        <select id="tipe" name="tipe" class="mt-1 block w-full py-2.5 px-3 border border-gray-300 bg-white rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm">
                            <option value="semua" <?php echo ($tipe_terpilih == 'semua') ? 'selected' : ''; ?>>Semua Tipe</option>
                            <?php foreach ($tipe_bus_list as $tipe) : ?>
                                <option value="<?php echo htmlspecialchars($tipe['tipe_bus']); ?>" <?php echo ($tipe_terpilih == $tipe['tipe_bus']) ? 'selected' : ''; ?>>
                                    <?php echo htmlspecialchars($tipe['tipe_bus']); ?>
                                </option>
                            <?php endforeach; ?>
                        </select>
                    </div>
                    <div>
                        <label for="tanggal" class="block text-sm font-medium text-gray-700">Tanggal Keberangkatan</label>
                        <input type="date" id="tanggal" name="tanggal" value="<?php echo htmlspecialchars($tanggal_terpilih); ?>" class="mt-1 block w-full py-2 px-3 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm" required>
                    </div>
                    <button type="submit" class="w-full bg-blue-600 text-white font-bold py-2.5 px-4 rounded-md hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition-colors flex items-center justify-center">
                        <i class="fa-solid fa-magnifying-glass mr-2"></i> Cari Tiket
                    </button>
                </form>
            </div>
        </div>

        <!-- Hasil Pencarian -->
        <div class="container mx-auto px-6 py-8 space-y-6">
            <?php if ($search_performed) : ?>
                <?php if (count($hasil_pencarian) > 0) : ?>
                    <h2 class="text-2xl font-bold text-gray-800">Hasil Pencarian untuk <span class="text-blue-600"><?php echo htmlspecialchars(format_tanggal_indonesia($tanggal_terpilih)); ?></span></h2>
                    <?php foreach ($hasil_pencarian as $jadwal) : ?>
                        <div class="bg-white rounded-xl shadow-lg overflow-hidden flex flex-col md:flex-row transition-all duration-300 hover:shadow-2xl hover:-translate-y-1 border border-gray-100">
                            <div class="md:w-1/3">
                                <img src="https://picsum.photos/400/300?random=<?php echo $jadwal['jadwal_id']; ?>" alt="Gambar Bus <?php echo htmlspecialchars($jadwal['nama_bus']); ?>" class="object-cover w-full h-48 md:h-full">
                            </div>
                            <div class="p-6 flex-grow flex flex-col justify-between md:w-2/3 w-full">
                                <div>
                                    <div class="flex justify-between items-start">
                                        <h3 class="text-2xl font-bold text-gray-900"><?php echo htmlspecialchars($jadwal['nama_bus']); ?></h3>
                                        <span class="inline-block bg-blue-100 text-blue-800 text-xs font-semibold mr-2 px-2.5 py-1 rounded-full">
                                            <?php echo htmlspecialchars($jadwal['tipe_bus']); ?>
                                        </span>
                                    </div>
                                    <div class="flex items-center text-gray-600 mt-2">
                                        <span class="font-semibold"><?php echo htmlspecialchars($jadwal['terminal_asal']); ?></span>
                                        <i class="fa-solid fa-arrow-right-long mx-3 text-gray-400"></i>
                                        <span class="font-semibold"><?php echo htmlspecialchars($jadwal['terminal_tujuan']); ?></span>
                                    </div>
                                    <div class="flex items-center text-gray-500 mt-4 space-x-6 text-sm">
                                        <div class="flex items-center space-x-2">
                                            <i class="fa-solid fa-clock text-blue-500"></i>
                                            <div>
                                                <div class="text-xs">Berangkat</div>
                                                <div class="font-bold text-gray-800"><?php echo date('H:i', strtotime($jadwal['waktu_berangkat'])); ?> WIB</div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                                <div class="mt-6 flex justify-between items-center">
                                    <div>
                                        <p class="text-sm text-gray-500">Harga mulai dari</p>
                                        <p class="text-2xl font-bold text-orange-600"><?php echo format_rupiah($jadwal['harga']); ?></p>
                                    </div>
                                    <a href="beli_tiket.php?jadwal_id=<?php echo $jadwal['jadwal_id']; ?>" class="bg-orange-500 text-white font-bold py-3 px-6 rounded-lg hover:bg-orange-600 transition-colors text-center shadow-lg hover:shadow-xl transform hover:-translate-y-0.5">
                                        Pesan Sekarang
                                    </a>
                                </div>
                            </div>
                        </div>
                    <?php endforeach; ?>
                <?php else : ?>
                    <div class="bg-white text-center p-12 rounded-lg shadow-md border">
                        <i class="fa-solid fa-bus-simple text-5xl text-yellow-400 mb-4"></i>
                        <h3 class="text-2xl font-bold text-gray-700">Jadwal Tidak Ditemukan</h3>
                        <p class="text-gray-500 mt-2">Maaf, tidak ada jadwal yang tersedia untuk rute dan tanggal yang Anda pilih. <br>Silakan coba cari untuk tanggal atau rute lain.</p>
                    </div>
                <?php endif; ?>
            <?php else : ?>
                <!-- Welcome message before search -->
                <div class="text-center bg-transparent p-10">
                    <div class="inline-block bg-blue-100 text-blue-600 p-5 rounded-full mb-4">
                        <i class="fa-solid fa-magnifying-glass text-4xl"></i>
                    </div>
                    <h2 class="text-3xl font-bold text-gray-800">Mulai Petualangan Anda</h2>
                    <p class="text-gray-600 mt-2 max-w-xl mx-auto">Gunakan form pencarian di atas untuk menemukan jadwal bus terbaik sesuai tujuan dan waktu yang Anda inginkan.</p>
                </div>

                <!-- Rekomendasi Section -->
                <?php if (!empty($rekomendasi_list)) : ?>
                    <div class="mt-8">
                        <div class="flex items-center justify-between mb-6">
                            <h2 class="text-2xl font-bold text-gray-800 flex items-center">
                                <i class="fa-solid fa-fire text-orange-500 mr-3"></i> Rekomendasi Perjalanan
                            </h2>
                        </div>
                        <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                            <?php foreach ($rekomendasi_list as $rek) : ?>
                                <div class="bg-white rounded-xl shadow-md overflow-hidden hover:shadow-xl transition-all duration-300 transform hover:-translate-y-1 border border-gray-100 group">
                                    <div class="relative h-48 overflow-hidden">
                                        <img src="https://picsum.photos/400/300?random=<?php echo $rek['jadwal_id']; ?>" alt="<?php echo htmlspecialchars($rek['nama_bus']); ?>" class="w-full h-full object-cover transition-transform duration-500 group-hover:scale-110">
                                        <div class="absolute top-3 right-3 bg-white/90 backdrop-blur-sm px-3 py-1 rounded-full text-xs font-bold text-blue-600 shadow-sm">
                                            <?php echo htmlspecialchars($rek['tipe_bus']); ?>
                                        </div>
                                    </div>
                                    <div class="p-5">
                                        <h3 class="text-lg font-bold text-gray-800 mb-1"><?php echo htmlspecialchars($rek['nama_bus']); ?></h3>
                                        <div class="flex items-center text-gray-500 text-sm mb-4">
                                            <span class="truncate max-w-[40%]"><?php echo htmlspecialchars($rek['rute_asal']); ?></span>
                                            <i class="fa-solid fa-arrow-right mx-2 text-xs text-gray-300"></i>
                                            <span class="truncate max-w-[40%]"><?php echo htmlspecialchars($rek['rute_tujuan']); ?></span>
                                        </div>
                                        <div class="flex items-center justify-between pt-4 border-t border-gray-50">
                                            <div>
                                                <p class="text-xs text-gray-400">Harga Tiket</p>
                                                <p class="text-lg font-bold text-orange-600"><?php echo format_rupiah($rek['harga']); ?></p>
                                            </div>
                                            <a href="beli_tiket.php?jadwal_id=<?php echo $rek['jadwal_id']; ?>" class="bg-blue-50 text-blue-600 hover:bg-blue-600 hover:text-white p-2 rounded-lg transition-colors">
                                                <i class="fa-solid fa-arrow-right"></i>
                                            </a>
                                        </div>
                                    </div>
                                </div>
                            <?php endforeach; ?>
                        </div>
                    </div>
                <?php endif; ?>
            <?php endif; ?>
        </div>
    </main>

    <!-- Footer -->
    <footer class="bg-gray-800 text-white py-6 mt-12">
        <div class="container mx-auto px-6 text-center">
            <p>&copy; <?php echo date('Y'); ?> BusKita. Semua hak dilindungi.</p>
        </div>
    </footer>

    <?php
    // Memanggil widget chat melayang
    if (file_exists(__DIR__ . '/../includes/_floating_chat.php')) {
        include __DIR__ . '/../includes/_floating_chat.php';
    }
    ?>
</body>
</html>