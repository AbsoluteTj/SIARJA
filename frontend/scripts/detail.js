document.addEventListener('DOMContentLoaded', async () => {
    const urlParams = new URLSearchParams(window.location.search);
    const arsipId = urlParams.get('id');

    if (!arsipId) {
        const container = document.getElementById('detailContainer');
        if (container) container.innerHTML = '<p style="text-align: center; color: red;">ID Arsip tidak ditemukan.</p>';
        return;
    }

    try {
        const response = await fetch(`/api/arsip/${arsipId}/`);
        if (!response.ok) throw new Error('Arsip tidak ditemukan.');
        
        const arsip = await response.json();
        console.log("Data diterima:", arsip); // Cek nama field di console browser (F12)
        renderArsipDetail(arsip);
    } catch (error) {
        console.error(error);
        const container = document.getElementById('detailContainer');
        if (container) container.innerHTML = `<p style="text-align: center; color: red;">${error.message}</p>`;
    }
});

function renderArsipDetail(arsip) {
    // Helper untuk mengisi text atau strip (-) jika kosong
    const setText = (id, value) => {
        const el = document.getElementById(id);
        if (el) el.textContent = value || '-';
    };

    setText('uraian_informasi_title', arsip.uraian_informasi);
    setText('nomor_berkas', arsip.nomor_berkas);
    setText('kode_klasifikasi', arsip.kode_klasifikasi);
    setText('kurun_waktu', arsip.kurun_waktu);
    setText('jumlah', arsip.jumlah);
    setText('tingkat_perkembangan', arsip.tingkat_perkembangan);
    setText('keterangan', arsip.keterangan);
    setText('nomor_definitif_boks', arsip.nomor_definitif_boks);
    setText('lokasi_simpan', arsip.lokasi_simpan);
    setText('jangka_simpan', arsip.jangka_simpan);
    setText('nasib_akhir', arsip.nasib_akhir);
    
    // Perbaikan RAK: Coba beberapa kemungkinan nama field
    setText('rak_arsip', arsip.rak_arsip || arsip.rak);
    setText('kategori_arsip', arsip.kategori_arsip);

    // Perbaikan TANGGAL: Coba tanggal_unggah atau created_at
    const tglElement = document.getElementById('tanggal_unggah');
    const tglRaw = arsip.tanggal_unggah || arsip.created_at || arsip.uploaded_at;
    if (tglElement) {
        if (tglRaw) {
            const date = new Date(tglRaw);
            tglElement.textContent = date.toLocaleDateString('id-ID', {
                day: '2-digit', month: 'long', year: 'numeric'
            });
        } else {
            tglElement.textContent = '-';
        }
    }

    // Perbaikan LOGIKA DOWNLOAD
    const fileContainer = document.getElementById('file_lampiran_container');
    if (fileContainer && arsip.file_lampiran) {
        let relativePath = arsip.file_lampiran;
        const mediaIndex = relativePath.indexOf('/media/');
        if (mediaIndex !== -1) {
            relativePath = relativePath.substring(mediaIndex + 7);
        }
        
        fileContainer.innerHTML = `
            <h4 style="margin-bottom: 1rem;">File Lampiran</h4>
            <a href="/api/arsip/download/${relativePath}/" id="download_link" class="btn" style="display: inline-block;">Unduh File</a>
        `;
    } else if (fileContainer) {
        fileContainer.innerHTML = '<p><strong>File Lampiran:</strong> Tidak ada file.</p>';
    }
}