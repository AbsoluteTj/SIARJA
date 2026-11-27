async function fetchStats() {
    try {
        const response = await fetch('/api/arsip/');
        const data = await response.json();
        document.getElementById('totalArsips').textContent = data.length;
    } catch (error) {
        console.error('Error fetching stats:', error);
    }
}
document.addEventListener('DOMContentLoaded', fetchStats);