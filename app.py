import os
from datetime import datetime, date, timedelta
from collections import OrderedDict
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

basedir = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config['SECRET_KEY'] = 'ganti-dengan-secret-key-anda-sendiri'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'database.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# ==========================================================
# MODELS
# ==========================================================

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


class Pemilik(db.Model):
    """Data mahasiswa/civitas yang menitipkan helm."""
    id = db.Column(db.Integer, primary_key=True)
    nama = db.Column(db.String(100), nullable=False)
    nim = db.Column(db.String(20), unique=True, nullable=False)
    no_hp = db.Column(db.String(20), nullable=False)
    plat_motor = db.Column(db.String(20), nullable=False)

    penitipan = db.relationship(
        'Penitipan', backref='pemilik', cascade='all, delete-orphan', lazy=True
    )


class Penitipan(db.Model):
    """Transaksi penitipan helm, terkait ke Pemilik (relasi 1-ke-banyak)."""
    id = db.Column(db.Integer, primary_key=True)
    pemilik_id = db.Column(db.Integer, db.ForeignKey('pemilik.id'), nullable=False)
    kode_helm = db.Column(db.String(20), nullable=False)
    tanggal_masuk = db.Column(db.String(20), nullable=False)
    jam_masuk = db.Column(db.String(10), nullable=False)
    tanggal_keluar = db.Column(db.String(20), nullable=True)
    jam_keluar = db.Column(db.String(10), nullable=True)
    status = db.Column(db.String(20), nullable=False, default='Dititipkan')
    biaya = db.Column(db.Integer, nullable=False, default=2000)


# ==========================================================
# AUTH HELPER
# ==========================================================

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'admin_id' not in session:
            flash('Silakan login terlebih dahulu untuk mengakses halaman ini.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


# ==========================================================
# PUBLIC ROUTES
# ==========================================================

@app.route('/')
def index():
    total_pemilik = Pemilik.query.count()
    total_aktif = Penitipan.query.filter_by(status='Dititipkan').count()
    return render_template('index.html', total_pemilik=total_pemilik, total_aktif=total_aktif)


@app.route('/cek-status', methods=['GET', 'POST'])
def cek_status():
    hasil = None
    if request.method == 'POST':
        nim = request.form.get('nim', '').strip()
        if not nim or not nim.isdigit():
            flash('NIM wajib diisi dan hanya berupa angka.', 'danger')
        else:
            pemilik = Pemilik.query.filter_by(nim=nim).first()
            if pemilik:
                hasil = Penitipan.query.filter_by(pemilik_id=pemilik.id) \
                    .order_by(Penitipan.id.desc()).all()
            else:
                flash('Data dengan NIM tersebut tidak ditemukan.', 'danger')
    return render_template('cek_status.html', hasil=hasil)


# ==========================================================
# AUTH ROUTES
# ==========================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Username dan password wajib diisi.', 'danger')
            return render_template('login.html')

        admin = Admin.query.filter_by(username=username).first()
        if admin and check_password_hash(admin.password, password):
            session['admin_id'] = admin.id
            session['admin_username'] = admin.username
            flash(f'Selamat datang, {admin.username}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Username atau password salah.', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah logout.', 'info')
    return redirect(url_for('login'))


# ==========================================================
# DASHBOARD (fitur wajib no. 3 & 4)
# ==========================================================

@app.route('/admin/dashboard')
@login_required
def dashboard():
    total_pemilik = Pemilik.query.count()
    total_penitipan = Penitipan.query.count()
    total_aktif = Penitipan.query.filter_by(status='Dititipkan').count()

    today = date.today().strftime('%Y-%m-%d')
    penitipan_hari_ini = Penitipan.query.filter_by(tanggal_masuk=today).count()

    total_pendapatan = db.session.query(db.func.sum(Penitipan.biaya)) \
        .filter_by(status='Sudah Diambil').scalar() or 0
    pendapatan_hari_ini = db.session.query(db.func.sum(Penitipan.biaya)) \
        .filter_by(status='Sudah Diambil', tanggal_keluar=today).scalar() or 0

    transaksi_terbaru = Penitipan.query.order_by(Penitipan.id.desc()).limit(5).all()

    # Rekap jumlah penitipan 7 hari terakhir (untuk grafik), diambil live dari DB
    rekap = OrderedDict()
    for i in range(6, -1, -1):
        d = (date.today() - timedelta(days=i)).strftime('%Y-%m-%d')
        rekap[d] = Penitipan.query.filter_by(tanggal_masuk=d).count()

    return render_template(
        'dashboard.html',
        total_pemilik=total_pemilik,
        total_penitipan=total_penitipan,
        total_aktif=total_aktif,
        penitipan_hari_ini=penitipan_hari_ini,
        total_pendapatan=total_pendapatan,
        pendapatan_hari_ini=pendapatan_hari_ini,
        transaksi_terbaru=transaksi_terbaru,
        rekap_label=list(rekap.keys()),
        rekap_data=list(rekap.values()),
    )


# ==========================================================
# CRUD ENTITAS 1: PEMILIK
# ==========================================================

@app.route('/admin/pemilik')
@login_required
def pemilik_list():
    q = request.args.get('q', '').strip()
    query = Pemilik.query
    if q:
        query = query.filter(db.or_(Pemilik.nama.ilike(f'%{q}%'), Pemilik.nim.ilike(f'%{q}%')))
    data = query.order_by(Pemilik.id.desc()).all()
    return render_template('pemilik_list.html', data=data, q=q)


def validasi_pemilik(nama, nim, no_hp, plat_motor, id_sekarang=None):
    errors = []
    if not nama:
        errors.append('Nama wajib diisi.')
    if not nim or not nim.isdigit():
        errors.append('NIM wajib diisi dan hanya berupa angka.')
    else:
        existing = Pemilik.query.filter_by(nim=nim).first()
        if existing and existing.id != id_sekarang:
            errors.append('NIM sudah terdaftar.')
    if not no_hp or not no_hp.isdigit():
        errors.append('No HP wajib diisi dan hanya berupa angka.')
    if not plat_motor:
        errors.append('Plat motor wajib diisi.')
    return errors


@app.route('/admin/pemilik/tambah', methods=['GET', 'POST'])
@login_required
def pemilik_tambah():
    if request.method == 'POST':
        nama = request.form.get('nama', '').strip()
        nim = request.form.get('nim', '').strip()
        no_hp = request.form.get('no_hp', '').strip()
        plat_motor = request.form.get('plat_motor', '').strip()

        errors = validasi_pemilik(nama, nim, no_hp, plat_motor)
        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('pemilik_form.html', data=request.form, mode='tambah')

        pemilik = Pemilik(nama=nama, nim=nim, no_hp=no_hp, plat_motor=plat_motor)
        db.session.add(pemilik)
        db.session.commit()
        flash('Data pemilik berhasil ditambahkan.', 'success')
        return redirect(url_for('pemilik_list'))
    return render_template('pemilik_form.html', data=None, mode='tambah')


@app.route('/admin/pemilik/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def pemilik_edit(id):
    pemilik = Pemilik.query.get_or_404(id)
    if request.method == 'POST':
        nama = request.form.get('nama', '').strip()
        nim = request.form.get('nim', '').strip()
        no_hp = request.form.get('no_hp', '').strip()
        plat_motor = request.form.get('plat_motor', '').strip()

        errors = validasi_pemilik(nama, nim, no_hp, plat_motor, id_sekarang=id)
        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('pemilik_form.html', data=request.form, mode='edit', id=id)

        pemilik.nama = nama
        pemilik.nim = nim
        pemilik.no_hp = no_hp
        pemilik.plat_motor = plat_motor
        db.session.commit()
        flash('Data pemilik berhasil diperbarui.', 'success')
        return redirect(url_for('pemilik_list'))
    return render_template('pemilik_form.html', data=pemilik, mode='edit', id=id)


@app.route('/admin/pemilik/hapus/<int:id>', methods=['POST'])
@login_required
def pemilik_hapus(id):
    pemilik = Pemilik.query.get_or_404(id)
    db.session.delete(pemilik)
    db.session.commit()
    flash('Data pemilik berhasil dihapus.', 'success')
    return redirect(url_for('pemilik_list'))


# ==========================================================
# CRUD ENTITAS 2: PENITIPAN (relasi ke Pemilik)
# ==========================================================

@app.route('/admin/penitipan')
@login_required
def penitipan_list():
    status_filter = request.args.get('status', '')
    query = Penitipan.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    data = query.order_by(Penitipan.id.desc()).all()
    return render_template('penitipan_list.html', data=data, status_filter=status_filter)


@app.route('/admin/penitipan/tambah', methods=['GET', 'POST'])
@login_required
def penitipan_tambah():
    daftar_pemilik = Pemilik.query.order_by(Pemilik.nama).all()
    if request.method == 'POST':
        pemilik_id = request.form.get('pemilik_id', '')
        kode_helm = request.form.get('kode_helm', '').strip()
        biaya = request.form.get('biaya', '2000').strip()

        errors = []
        if not pemilik_id:
            errors.append('Pemilik wajib dipilih.')
        if not kode_helm:
            errors.append('Kode helm wajib diisi.')
        else:
            aktif = Penitipan.query.filter_by(kode_helm=kode_helm, status='Dititipkan').first()
            if aktif:
                errors.append(f'Kode helm "{kode_helm}" masih berstatus dititipkan dan belum diambil.')
        if not biaya.isdigit():
            errors.append('Biaya harus berupa angka.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('penitipan_form.html', daftar_pemilik=daftar_pemilik,
                                    data=request.form, mode='tambah')

        now = datetime.now()
        penitipan = Penitipan(
            pemilik_id=int(pemilik_id),
            kode_helm=kode_helm,
            tanggal_masuk=now.strftime('%Y-%m-%d'),
            jam_masuk=now.strftime('%H:%M'),
            status='Dititipkan',
            biaya=int(biaya),
        )
        db.session.add(penitipan)
        db.session.commit()
        flash('Penitipan helm berhasil dicatat.', 'success')
        return redirect(url_for('penitipan_list'))
    return render_template('penitipan_form.html', daftar_pemilik=daftar_pemilik, data=None, mode='tambah')


@app.route('/admin/penitipan/ambil/<int:id>', methods=['POST'])
@login_required
def penitipan_ambil(id):
    penitipan = Penitipan.query.get_or_404(id)
    if penitipan.status == 'Dititipkan':
        now = datetime.now()
        penitipan.status = 'Sudah Diambil'
        penitipan.tanggal_keluar = now.strftime('%Y-%m-%d')
        penitipan.jam_keluar = now.strftime('%H:%M')
        db.session.commit()
        flash('Helm berhasil diambil / dikembalikan ke pemilik.', 'success')
    else:
        flash('Helm ini sudah diambil sebelumnya.', 'warning')
    return redirect(url_for('penitipan_list'))


@app.route('/admin/penitipan/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def penitipan_edit(id):
    penitipan = Penitipan.query.get_or_404(id)
    daftar_pemilik = Pemilik.query.order_by(Pemilik.nama).all()
    if request.method == 'POST':
        pemilik_id = request.form.get('pemilik_id', '')
        kode_helm = request.form.get('kode_helm', '').strip()
        biaya = request.form.get('biaya', '').strip()

        errors = []
        if not pemilik_id:
            errors.append('Pemilik wajib dipilih.')
        if not kode_helm:
            errors.append('Kode helm wajib diisi.')
        if not biaya.isdigit():
            errors.append('Biaya harus berupa angka.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('penitipan_form.html', daftar_pemilik=daftar_pemilik,
                                    data=request.form, mode='edit', id=id)

        penitipan.pemilik_id = int(pemilik_id)
        penitipan.kode_helm = kode_helm
        penitipan.biaya = int(biaya)
        db.session.commit()
        flash('Data penitipan berhasil diperbarui.', 'success')
        return redirect(url_for('penitipan_list'))
    return render_template('penitipan_form.html', daftar_pemilik=daftar_pemilik,
                            data=penitipan, mode='edit', id=id)


@app.route('/admin/penitipan/hapus/<int:id>', methods=['POST'])
@login_required
def penitipan_hapus(id):
    penitipan = Penitipan.query.get_or_404(id)
    db.session.delete(penitipan)
    db.session.commit()
    flash('Data penitipan berhasil dihapus.', 'success')
    return redirect(url_for('penitipan_list'))


# ==========================================================
# INISIALISASI DATABASE
# ==========================================================

def buat_admin_default():
    if not Admin.query.filter_by(username='admin').first():
        admin = Admin(username='admin', password=generate_password_hash('admin123'))
        db.session.add(admin)
        db.session.commit()


@app.cli.command('init-db')
def init_db():
    """Jalankan dengan: flask --app app init-db"""
    db.create_all()
    buat_admin_default()
    print('Database berhasil diinisialisasi. Login admin default -> username: admin | password: admin123')


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        buat_admin_default()
    app.run(debug=True)
