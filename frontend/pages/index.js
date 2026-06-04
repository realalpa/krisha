import { useState, useEffect, useCallback } from 'react'
import Head from 'next/head'
import Link from 'next/link'
import styles from '../styles/Home.module.css'

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

const DISTRICTS = ['Есіл', 'Алматы', 'Байконур', 'Нұра', 'Сарыарқа']
const ROOMS = [
  { label: 'Все', value: '' },
  { label: '1', value: '1' },
  { label: '2', value: '2' },
  { label: '3', value: '3' },
  { label: '4+', value: '4' },
]

function fmt(n) {
  if (!n) return '—'
  if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + ' млн ₸'
  return Math.round(n).toLocaleString('ru-RU') + ' ₸'
}

function fmtM2(n) {
  if (!n) return ''
  return Math.round(n / 1000).toLocaleString('ru-RU') + 'k ₸/м²'
}

export default function Home() {
  const [listings, setListings] = useState([])
  const [stats, setStats] = useState(null)
  const [filters, setFilters] = useState({ rooms: '', district: '', min_price: '', max_price: '' })
  const [scraping, setScraping] = useState(false)
  const [isScrapingActive, setIsScrapingActive] = useState(false)
  const [toast, setToast] = useState(null)
  const [loading, setLoading] = useState(false)

  const fetchStats = useCallback(async () => {
    try {
      const res = await fetch(`${API}/listings/stats`)
      if (res.ok) setStats(await res.json())
    } catch {}
  }, [])

  const fetchListings = useCallback(async (f = filters) => {
    setLoading(true)
    const params = new URLSearchParams()
    if (f.rooms) params.append('rooms', f.rooms)
    if (f.district) params.append('district', f.district)
    if (f.min_price) params.append('min_price', f.min_price)
    if (f.max_price) params.append('max_price', f.max_price)
    params.append('limit', '100')
    try {
      const res = await fetch(`${API}/listings/?${params}`)
      if (res.ok) setListings(await res.json())
    } catch {}
    setLoading(false)
  }, [filters])

  const checkScrapingStatus = useCallback(async () => {
    try {
      const res = await fetch(`${API}/scraper/active`)
      if (res.ok) {
        const data = await res.json()
        return data.is_scraping
      }
    } catch {}
    return false
  }, [])

  // On mount: load data + check if scraping is already running
  useEffect(() => {
    fetchStats()
    fetchListings()
    checkScrapingStatus().then(active => setIsScrapingActive(active))
  }, [])

  // Poll every 5s while scraping is active, auto-refresh when done
  useEffect(() => {
    if (!isScrapingActive) return
    const interval = setInterval(async () => {
      const active = await checkScrapingStatus()
      if (!active) {
        setIsScrapingActive(false)
        fetchStats()
        fetchListings()
        setToast({ type: 'success', text: 'Скрапинг завершён! Данные обновлены.' })
        setTimeout(() => setToast(null), 5000)
      }
    }, 5000)
    return () => clearInterval(interval)
  }, [isScrapingActive])

  const startScrape = async () => {
    setScraping(true)
    setToast(null)
    try {
      const res = await fetch(`${API}/scraper/start`, { method: 'POST' })
      if (res.ok) {
        setIsScrapingActive(true)
        setToast({ type: 'success', text: 'Скрапинг запущен. Данные обновятся автоматически.' })
      } else if (res.status === 409) {
        setToast({ type: 'error', text: 'Скрапинг уже запущен. Дождитесь завершения.' })
      } else {
        setToast({ type: 'error', text: 'Не удалось запустить скрапинг.' })
      }
    } catch {
      setToast({ type: 'error', text: 'Нет соединения с сервером.' })
    }
    setScraping(false)
    setTimeout(() => setToast(null), 6000)
  }

  const applyFilters = () => fetchListings(filters)

  const resetFilters = () => {
    const empty = { rooms: '', district: '', min_price: '', max_price: '' }
    setFilters(empty)
    fetchListings(empty)
  }

  const setRoom = (val) => setFilters(f => ({ ...f, rooms: val }))

  return (
    <>
      <Head>
        <title>Kirsha — Квартиры в Астане</title>
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="true" />
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet" />
      </Head>

      <div className={styles.page}>

        {/* ── PROGRESS BAR ── */}
        {isScrapingActive && <div className={styles.progressBar} />}

        {/* ── HERO ── */}
        <header className={styles.hero}>
          <div className={styles.heroInner}>

            <nav className={styles.nav}>
              <div className={styles.logo}>
                <div className={styles.logoMark}>⬡</div>
                Kirsha
              </div>
              <button
                className={`${styles.scrapeBtn} ${isScrapingActive ? styles.scrapeBtnActive : ''}`}
                onClick={startScrape}
                disabled={scraping || isScrapingActive}
              >
                {isScrapingActive
                  ? <><span className={styles.spinner} /> Скрапинг идёт…</>
                  : scraping
                    ? <><span className={styles.spinner} /> Запускается…</>
                    : '↻ Обновить данные'
                }
              </button>
            </nav>

            <div className={styles.heroText}>
              <h1 className={styles.heroTitle}>Квартиры в Астане</h1>
              <p className={styles.heroSub}>Актуальные предложения с krisha.kz</p>
            </div>

            {stats && (
              <div className={styles.heroStats}>
                {[
                  { label: 'Объявлений', value: stats.total.toLocaleString('ru-RU') },
                  { label: 'Средняя цена', value: fmt(stats.avg_price) },
                  { label: 'Мин. цена', value: fmt(stats.min_price) },
                  { label: 'Средняя площадь', value: `${stats.avg_area} м²` },
                ].map(s => (
                  <div key={s.label} className={styles.statGlass}>
                    <div className={styles.statGlassVal}>{s.value}</div>
                    <div className={styles.statGlassLabel}>{s.label}</div>
                  </div>
                ))}
              </div>
            )}

          </div>
        </header>

        {/* ── TOAST ── */}
        {toast && (
          <div className={styles.toastWrap}>
            <div className={`${styles.toast} ${toast.type === 'success' ? styles.toastSuccess : styles.toastError}`}>
              {toast.type === 'success' ? '✓' : '!'} {toast.text}
            </div>
          </div>
        )}

        {/* ── FILTERS ── */}
        <div className={styles.filterWrap}>
          <div className={styles.filterCard}>

            <div className={styles.filterSection}>
              <span className={styles.filterLabel}>Комнаты</span>
              <div className={styles.roomPills}>
                {ROOMS.map(r => (
                  <button
                    key={r.value}
                    className={`${styles.pill} ${filters.rooms === r.value ? styles.pillActive : ''}`}
                    onClick={() => setRoom(r.value)}
                  >
                    {r.label}
                  </button>
                ))}
              </div>
            </div>

            <div className={styles.filterDivider} />

            <div className={styles.filterSection}>
              <span className={styles.filterLabel}>Район</span>
              <select
                className={styles.filterSelect}
                value={filters.district}
                onChange={e => setFilters({ ...filters, district: e.target.value })}
              >
                <option value="">Все районы</option>
                {DISTRICTS.map(d => <option key={d} value={d}>{d}</option>)}
              </select>
            </div>

            <div className={styles.filterDivider} />

            <div className={styles.filterSection}>
              <span className={styles.filterLabel}>Цена (₸)</span>
              <div className={styles.priceInputs}>
                <input
                  className={styles.filterInput}
                  type="number"
                  placeholder="от"
                  value={filters.min_price}
                  onChange={e => setFilters({ ...filters, min_price: e.target.value })}
                />
                <span className={styles.priceDash}>—</span>
                <input
                  className={styles.filterInput}
                  type="number"
                  placeholder="до"
                  value={filters.max_price}
                  onChange={e => setFilters({ ...filters, max_price: e.target.value })}
                />
              </div>
            </div>

            <div className={styles.filterDivider} />

            <div className={styles.filterActions}>
              <button className={styles.searchBtn} onClick={applyFilters}>Найти</button>
              <button className={styles.resetBtn} onClick={resetFilters}>Сбросить</button>
            </div>

          </div>
        </div>

        {/* ── LISTINGS ── */}
        <main className={styles.main}>
          <div className={styles.listingsHeader}>
            {loading
              ? <span className={styles.loadingText}>Загрузка…</span>
              : <span className={styles.count}><strong>{listings.length}</strong> квартир найдено</span>
            }
          </div>

          {!loading && listings.length === 0 ? (
            <div className={styles.empty}>
              <div className={styles.emptyIcon}>🏙️</div>
              <div className={styles.emptyTitle}>Объявлений нет</div>
              <div className={styles.emptyText}>Нажмите «Обновить данные» чтобы запустить скрапинг</div>
            </div>
          ) : (
            <div className={styles.grid}>
              {listings.map(l => (
                <Link key={l.id} href={`/listing/${l.id}`} className={styles.card}>
                  <div className={styles.cardImageWrap}>
                    {l.photo_url
                      ? <img src={l.photo_url} alt="" className={styles.cardImage} />
                      : <div className={styles.cardImagePlaceholder} />
                    }
                    <div className={styles.cardOverlay} />
                    {l.area_m2 && <div className={styles.areaBadge}>{l.area_m2} м²</div>}
                    <div className={styles.cardPriceBlock}>
                      <div className={styles.cardPrice}>{fmt(l.price_kzt)}</div>
                      {l.price_per_m2 && <div className={styles.cardPriceM2}>{fmtM2(l.price_per_m2)}</div>}
                    </div>
                  </div>

                  <div className={styles.cardBody}>
                    <div className={styles.cardMeta}>
                      {[l.rooms && `${l.rooms}-комн.`, l.floor && `${l.floor}/${l.total_floors} эт.`]
                        .filter(Boolean).join(' · ')}
                    </div>
                    {l.address && <div className={styles.cardAddress}>{l.address}</div>}
                    {l.district && <div className={styles.districtBadge}>{l.district}</div>}
                  </div>
                </Link>
              ))}
            </div>
          )}
        </main>

      </div>
    </>
  )
}
