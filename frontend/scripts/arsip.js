async function fetchArsips(query = '', rak = '', tahun = '') {
    const arsipListContainer = document.getElementById('arsipList');
    try {
        let url = `/api/arsip/?search=${encodeURIComponent(query)}`;
        if (rak) url += `&rak_arsip=${encodeURIComponent(rak)}`;
        if (tahun) url += `&kurun_waktu=${encodeURIComponent(tahun)}`;
        
        const response = await fetch(url);
        const arsips = await response.json();
        renderArsips(arsips);
    } catch (error) {
        console.error('Error fetching arsip:', error);
        if (arsipListContainer) {
            arsipListContainer.innerHTML = '<tr><td colspan="6" style="text-align:center; color:#c53030;">Gagal memuat data.</td></tr>';
        }
    }
}

async function populateTahunFilter() {
    const tahunFilter = document.getElementById('tahunFilter');
    if (!tahunFilter) return;

    try {
        const response = await fetch('/api/arsip/');

        const arsips = await response.json();
        const tahunSet = new Set();
        arsips.forEach(arsip => { if (arsip.kurun_waktu) tahunSet.add(arsip.kurun_waktu); });

        const sortedTahun = Array.from(tahunSet).sort().reverse();
        tahunFilter.innerHTML = '<option value="">Semua Tahun</option>';
        sortedTahun.forEach(tahun => {
            const option = document.createElement('option');
            option.value = tahun;
            option.textContent = tahun;
            tahunFilter.appendChild(option);
        });
    } catch (error) {
        console.error('Error populating tahun filter:', error);
    }
}

function renderArsips(arsips) {
    const arsipListContainer = document.getElementById('arsipList');
    if (!arsipListContainer) return;

    arsipListContainer.innerHTML = '';
    if (arsips.length === 0) {
        arsipListContainer.innerHTML = '<tr><td colspan="6" style="text-align:center; color:#888;">Arsip tidak ditemukan.</td></tr>';
        return;
    }

    arsips.forEach(arsip => {
        const fileLink = arsip.file_lampiran ? `<a href="${arsip.file_lampiran}" target="_blank">Unduh</a>` : '—';
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${arsip.nomor_berkas || '-'}</td>
            <td>${arsip.uraian_informasi || '-'}</td>
            <td>${arsip.kurun_waktu || '-'}</td>
            <td>${arsip.rak_arsip || '-'}</td>
            <td>${arsip.kategori_arsip || '-'}</td>
            <td>
                ${fileLink} | 
                <a href="detail.html?id=${arsip.id}">Detail</a>
            </td>
        `;
        arsipListContainer.appendChild(row);
    });
}

// Inisialisasi Event Listener setelah DOM siap
document.addEventListener('DOMContentLoaded', () => {
    const searchInput = document.getElementById('searchInput');
    const rakFilter = document.getElementById('rakFilter');
    const tahunFilter = document.getElementById('tahunFilter');

    // Jalankan fungsi awal
    populateTahunFilter();
    fetchArsips();

    // Pasang listener hanya jika elemen ditemukan
    if (searchInput && rakFilter && tahunFilter) {
        const handleFilterChange = () => {
            fetchArsips(searchInput.value, rakFilter.value, tahunFilter.value);
        };

        searchInput.addEventListener('input', handleFilterChange);
        rakFilter.addEventListener('change', handleFilterChange);
        tahunFilter.addEventListener('change', handleFilterChange);
    }
});