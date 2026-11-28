import { useEffect, useState } from 'react'
import { Activity, ArrowDownRight, ArrowUpRight, Boxes, CircleDollarSign, LayoutDashboard, Package, Plus, ReceiptText, ShoppingCart } from 'lucide-react'

type Product = { id: number; name: string; sku: string | null; price: string; stock_quantity: number }
const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'
const money = (value: number) => new Intl.NumberFormat('pt-AO', { style: 'currency', currency: 'AOA', maximumFractionDigits: 0 }).format(value)

export default function App() {
  const [products, setProducts] = useState<Product[]>([])
  const [name, setName] = useState('')
  const [price, setPrice] = useState('')
  const [stock, setStock] = useState('0')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function loadProducts() {
    setLoading(true)
    try {
      const response = await fetch(`${API}/products`)
      if (!response.ok) throw new Error('Não foi possível carregar os produtos.')
      setProducts(await response.json())
      setError('')
    } catch {
      setError('Não foi possível ligar à API. Confirma se o backend está em execução.')
    } finally { setLoading(false) }
  }

  useEffect(() => { void loadProducts() }, [])

  async function addProduct(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    try {
      const response = await fetch(`${API}/products`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, price, stock_quantity: Number(stock) }),
      })
      if (!response.ok) throw new Error('Verifica os dados. O preço deve ser maior que zero.')
      setName(''); setPrice(''); setStock('0')
      await loadProducts()
    } catch (e) { setError(e instanceof Error ? e.message : 'Erro ao guardar produto.') }
  }

  const inventoryValue = products.reduce((sum, p) => sum + Number(p.price) * p.stock_quantity, 0)
  const lowStock = products.filter(p => p.stock_quantity <= 5).length

  return <div className="shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark">K</div><div><strong>KwanzaFlow</strong><small>GESTÃO SIMPLES</small></div></div>
      <div className="nav-label">MENU PRINCIPAL</div>
      <a className="nav active"><LayoutDashboard size={18}/> Visão geral</a>
      <a className="nav"><Package size={18}/> Produtos</a>
      <a className="nav"><ShoppingCart size={18}/> Vendas <span>Em breve</span></a>
      <a className="nav"><ReceiptText size={18}/> Despesas <span>Em breve</span></a>
      <div className="sidebar-bottom"><div className="avatar">KN</div><div><strong>Meu negócio</strong><small>Plano inicial</small></div></div>
    </aside>
    <main className="main">
      <header><div><p className="eyebrow">PAINEL DE CONTROLO</p><h1>Visão geral</h1><p className="muted">Acompanhe o seu negócio num só lugar.</p></div><div className="date-pill">AO · Kz</div></header>
      {error && <div className="alert">{error}</div>}
      <section className="stats">
        <article className="stat"><div className="stat-top"><span>Produtos registados</span><Package/></div><strong>{products.length}</strong><small>Itens no catálogo</small></article>
        <article className="stat"><div className="stat-top"><span>Valor em stock</span><CircleDollarSign/></div><strong>{money(inventoryValue)}</strong><small>Com base no preço de venda</small></article>
        <article className="stat"><div className="stat-top"><span>Stock baixo</span><Activity/></div><strong>{lowStock}</strong><small>Produtos com 5 ou menos unidades</small></article>
      </section>
      <section className="content-grid">
        <article className="panel">
          <div className="panel-heading"><div><h2>Os seus produtos</h2><p>Catálogo e disponibilidade actual</p></div><span className="count">{products.length} itens</span></div>
          {loading ? <p className="empty">A carregar produtos...</p> : products.length === 0 ? <p className="empty">Ainda não existem produtos. Registe o primeiro ao lado.</p> :
            <div className="table-wrap"><table><thead><tr><th>PRODUTO</th><th>PREÇO</th><th>QUANTIDADE</th><th>ESTADO</th></tr></thead><tbody>
              {products.map(p => <tr key={p.id}><td><strong>{p.name}</strong><small>{p.sku || `SKU-${p.id}`}</small></td><td>{money(Number(p.price))}</td><td>{p.stock_quantity}</td><td><span className={p.stock_quantity <= 5 ? 'status warn' : 'status'}>{p.stock_quantity <= 5 ? 'Stock baixo' : 'Disponível'}</span></td></tr>)}
            </tbody></table></div>}
        </article>
        <article className="panel form-panel">
          <div className="panel-heading"><div><h2>Novo produto</h2><p>Adicione um artigo ao catálogo</p></div><div className="plus"><Plus size={18}/></div></div>
          <form onSubmit={addProduct}>
            <label>Nome do produto<input required minLength={2} value={name} onChange={e=>setName(e.target.value)} placeholder="Ex.: Arroz 5 kg"/></label>
            <label>Preço de venda (Kz)<input required type="number" min="0.01" step="0.01" value={price} onChange={e=>setPrice(e.target.value)} placeholder="4500"/></label>
            <label>Quantidade em stock<input required type="number" min="0" step="1" value={stock} onChange={e=>setStock(e.target.value)}/></label>
            <button type="submit"><Plus size={17}/> Guardar produto</button>
          </form>
        </article>
      </section>
      <footer><span>KwanzaFlow · Primeira versão de desenvolvimento</span><span><ArrowUpRight size={14}/> Feito para negócios angolanos</span></footer>
    </main>
  </div>
}
