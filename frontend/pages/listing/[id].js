import { useRouter } from 'next/router'
import { useState, useEffect } from 'react'
import Head from 'next/head'
import Link from 'next/link'
import styles from '../../styles/Listing.module.css'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

function fmt(n) {
  if (!n) return '—'
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + ' млн ₸'
  return Math.round(n).toLocaleString('ru-RU') + ' ₸'
}

function fmtM2(n) {
  if (!n) return '—'
  return Math.round(n).toLocaleString('ru-RU') + ' ₸/м²'
}

const DETAIL_ROWS = [
  { key: 'rooms',       label: 'Комнат',       fmt: v => v ? `${v}-комнатная` : '—' },
  { key: 'area_m2',     label: 'Площадь',      fmt: v => v ? `${v} м²` : '—' },
  { key: 'floor',       label: 'Этаж',         fmt: (v, l) => v ? `${v} из ${l.total_floors}` : '—' },
  { key: 'district',    label: 'Район',        fmt: v => v || '—' },
  { key: 'price_per_m2',label: 'Цена за м²',  fmt: v => fmtM2(v) },
  { key: 'scraped_at',  label: 'Дата сбора',   fmt: v => v ? new Date(v).toLocaleDateString('ru-RU') : '—' },
]

export default function ListingPage() {
  const router = useRouter()
  const { id } = router.query
  const [listing, setListing] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!id) return
    setLoading(true)
    fetch(`${API}/listings/${id}`)
      .then(res => {
        if (!res.ok) throw new Error('Объявление не найдено')
        return res.json()
      })
      .then(data => { setListing(data); setLoading(false) })
      .catch(err => { setError(err.message); setLoading(false) })
  }, [id])

  if (loading) return (
    <div className={styles.center}>
      <div className={styles.spinner} />
    </div>
  )

  if (error) return (
    <div className={styles.center}>
      <div className={styles.errorIcon}>🏚️</div>
      <div className={styles.errorTitle}>{error}</div>
      <Link href="/" className={styles.backBtn}>← Вернуться к списку</Link>
    </div>
  )

  const l = listing
  const title = [l.rooms && `${l.rooms}-комн.`, l.area_m2 && `${l.area_m2} м²`, l.district].filter(Boolean).join(' · ')

  return (
    <>
      <Head>
        <title>{title || 'Квартира'} — Kirsha</title>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="true" />
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet" />
      </Head>

      <div className={styles.page}>

        {/* ── NAV ── */}
        <header className={styles.nav}>
          <div className={styles.navInner}>
            <Link href="/" className={styles.logo}>
              <div className={styles.logoMark}>⬡</div>
              Kirsha
            </Link>
            <Link href="/" className={styles.backLink}>← Все объявления</Link>
          </div>
        </header>

        <div className={styles.body}>

          {/* ── PHOTO ── */}
          <div className={styles.imageWrap}>
            {l.photo_url
              ? <img src={l.photo_url} alt="" className={styles.image} />
              : <div className={styles.imagePlaceholder}>
                  <span className={styles.placeholderIcon}>🏠</span>
                </div>
            }
            <div className={styles.imageOverlay} />
            <div className={styles.imagePriceBlock}>
              <div className={styles.imagePrice}>{fmt(l.price_kzt)}</div>
              <div className={styles.imagePriceM2}>{fmtM2(l.price_per_m2)}</div>
            </div>
          </div>

          <div className={styles.content}>

            {/* ── TITLE BLOCK ── */}
            <div className={styles.titleBlock}>
              <h1 className={styles.title}>{title || 'Квартира'}</h1>
              {l.address && <p className={styles.address}>📍 {l.address}</p>}
              {l.district && <span className={styles.districtBadge}>{l.district}</span>}
            </div>

            {/* ── STATS ROW ── */}
            <div className={styles.statsRow}>
              {[
                { label: 'Цена', value: fmt(l.price_kzt) },
                { label: 'Площадь', value: l.area_m2 ? `${l.area_m2} м²` : '—' },
                { label: 'Комнат', value: l.rooms || '—' },
                { label: 'Этаж', value: l.floor ? `${l.floor}/${l.total_floors}` : '—' },
              ].map(s => (
                <div key={s.label} className={styles.statBox}>
                  <div className={styles.statValue}>{s.value}</div>
                  <div className={styles.statLabel}>{s.label}</div>
                </div>
              ))}
            </div>

            {/* ── DETAIL TABLE ── */}
            <div className={styles.detailCard}>
              <h2 className={styles.detailTitle}>Характеристики</h2>
              <div className={styles.detailGrid}>
                {DETAIL_ROWS.map(row => (
                  <div key={row.key} className={styles.detailRow}>
                    <span className={styles.detailLabel}>{row.label}</span>
                    <span className={styles.detailValue}>{row.fmt(l[row.key], l)}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* ── ACTIONS ── */}
            <div className={styles.actions}>
              {l.url && (
                <a href={l.url} target="_blank" rel="noreferrer" className={styles.primaryBtn}>
                  Смотреть на Крыше ↗
                </a>
              )}
              <Link href="/" className={styles.secondaryBtn}>← Назад к списку</Link>
            </div>

          </div>
        </div>
      </div>
    </>
  )
}
