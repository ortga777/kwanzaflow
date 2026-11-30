
import { useEffect, useState } from 'react'
import {
  Activity,
  ArrowUpRight,
  Building2,
  CircleDollarSign,
  LayoutDashboard,
  LogOut,
  Package,
  Pencil,
  Plus,
  ReceiptText,
  ShoppingCart,
} from 'lucide-react'

import { apiRequest, ApiError } from './lib/api'
import {
  clearSession,
  createOrganization,
  getOrganizations,
  loadSession,
  loginUser,
  registerUser,
  saveSession,
} from './lib/auth'

import type {
  Organization,
  Session,
  User,
} from './lib/auth'

type Product = {
  id: number
  name: string
  sku: string | null
  price: string
  stock_quantity: number
  created_at: string
}

const money = (value: number) =>
  new Intl.NumberFormat('pt-AO', {
    style: 'currency',
    currency: 'AOA',
    maximumFractionDigits: 0,
  }).format(value)

function slugify(value: string) {
  return value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
}

export default function App() {
  const [session, setSession] = useState<Session | null>(() => loadSession())
  const [organizations, setOrganizations] = useState<Organization[]>([])
  const [organization, setOrganization] = useState<Organization | null>(null)
  const [products, setProducts] = useState<Product[]>([])

  const [authMode, setAuthMode] = useState<'login' | 'register'>('login')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  const [organizationName, setOrganizationName] = useState('')
  const [organizationSlug, setOrganizationSlug] = useState('')
  const [organizationNif, setOrganizationNif] = useState('')
  const [showOrganizationForm, setShowOrganizationForm] = useState(false)

  const [name, setName] = useState('')
  const [price, setPrice] = useState('')
  const [stock, setStock] = useState('0')

  const [editingProduct, setEditingProduct] = useState<Product | null>(null)
  const [editName, setEditName] = useState('')
  const [editPrice, setEditPrice] = useState('')

  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [organizationLoading, setOrganizationLoading] = useState(false)
  const [productsLoading, setProductsLoading] = useState(false)

  // Carregar as organizações do utilizador autenticado.
  useEffect(() => {
    if (!session) {
      setOrganizations([])
      setOrganization(null)
      setProducts([])
      return
    }

    let cancelled = false

    async function loadOrganizations() {
      setOrganizationLoading(true)
      setError('')

      try {
        const result = await getOrganizations(session!.access_token)

        if (cancelled) return

        setOrganizations(result)
        setOrganization(result[0] ?? null)
      } catch (err) {
        if (cancelled) return

        if (err instanceof ApiError && err.status === 401) {
          clearSession()
          setSession(null)
        } else {
          setError(
            err instanceof Error
              ? err.message
              : 'Não foi possível carregar as empresas.',
          )
        }
      } finally {
        if (!cancelled) setOrganizationLoading(false)
      }
    }

    void loadOrganizations()

    return () => {
      cancelled = true
    }
  }, [session])

  // Carregar produtos apenas da organização seleccionada.
  useEffect(() => {
    if (!session || !organization) {
      setProducts([])
      setProductsLoading(false)
      return
    }

    let cancelled = false

    async function loadProducts() {
      setProductsLoading(true)
      setError('')

      try {
        const result = await apiRequest<Product[]>(
          `/organizations/${organization!.id}/products`,
          { token: session!.access_token },
        )

        if (!cancelled) setProducts(result)
      } catch (err) {
        if (cancelled) return

        if (err instanceof ApiError && err.status === 401) {
          clearSession()
          setSession(null)
        } else {
          setError(
            err instanceof Error
              ? err.message
              : 'Não foi possível carregar os produtos.',
          )
        }
      } finally {
        if (!cancelled) setProductsLoading(false)
      }
    }

    void loadProducts()

    return () => {
      cancelled = true
    }
  }, [session, organization])

  async function handleAuthentication(event: React.FormEvent) {
    event.preventDefault()
    setLoading(true)
    setError('')

    try {
      if (authMode === 'register') {
        await registerUser({
          email,
          password,
          full_name: fullName,
        })
      }

      const result = await loginUser(email, password)

      const newSession: Session = {
        access_token: result.access_token,
        user: result.user,
      }

      saveSession(newSession)
      setSession(newSession)

      setPassword('')
      setFullName('')
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Não foi possível autenticar.',
      )
    } finally {
      setLoading(false)
    }
  }

  async function handleCreateOrganization(event: React.FormEvent) {
    event.preventDefault()

    if (!session) return

    setLoading(true)
    setError('')

    try {
      const created = await createOrganization(
        session.access_token,
        {
          name: organizationName,
          slug: organizationSlug,
          ...(organizationNif.trim()
            ? { nif: organizationNif.trim() }
            : {}),
        },
      )

      setOrganizations((current) => [...current, created])
      setOrganization(created)
      setOrganizationName('')
      setOrganizationSlug('')
      setOrganizationNif('')
    setShowOrganizationForm(false)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Não foi possível criar a empresa.',
      )
    } finally {
      setLoading(false)
    }
  }

  async function handleAddProduct(event: React.FormEvent) {
    event.preventDefault()

    if (!session || !organization) return

    setLoading(true)
    setError('')

    try {
      const created = await apiRequest<Product>(
        `/organizations/${organization.id}/products`,
        {
          method: 'POST',
          token: session.access_token,
          body: JSON.stringify({
            name,
            price,
            stock_quantity: Number(stock),
          }),
        },
      )

      setProducts((current) => [created, ...current])
      setName('')
      setPrice('')
      setStock('0')
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Não foi possível guardar o produto.',
      )
    } finally {
      setLoading(false)
    }
  }

  async function handleUpdateProduct(event: React.FormEvent) {
    event.preventDefault()

    if (!session || !organization || !editingProduct) return

    setLoading(true)
    setError('')

    try {
      const updated = await apiRequest<Product>(
        `/organizations/${organization.id}/products/${editingProduct.id}`,
        {
          method: 'PATCH',
          token: session.access_token,
          body: JSON.stringify({
            name: editName.trim(),
            price: editPrice,
          }),
        },
      )

      setProducts((current) =>
        current.map((product) =>
          product.id === updated.id ? updated : product,
        ),
      )

      setEditingProduct(null)
      setEditName('')
      setEditPrice('')
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Não foi possível actualizar o produto.',
      )
    } finally {
      setLoading(false)
    }
  }

  function handleLogout() {
    setEditingProduct(null)
    clearSession()
    setSession(null)
    setOrganizations([])
    setOrganization(null)
    setProducts([])
    setError('')
  }

  const inventoryValue = products.reduce(
    (sum, product) =>
      sum + Number(product.price) * product.stock_quantity,
    0,
  )

  const lowStock = products.filter(
    (product) => product.stock_quantity <= 5,
  ).length

  // Ecrã de autenticação.
  if (!session) {
    return (
      <div className="auth-shell">
        <div className="auth-card">
          <div className="brand auth-brand">
            <div className="brand-mark">K</div>
            <div>
              <strong>KwanzaFlow</strong>
              <small>GESTÃO EMPRESARIAL</small>
            </div>
          </div>

          <p className="eyebrow">BEM-VINDO AO KWANZAFLOW</p>

          <h1>
            {authMode === 'login'
              ? 'Entre na sua conta'
              : 'Crie a sua conta'}
          </h1>

          <p className="muted">
            {authMode === 'login'
              ? 'Aceda à gestão do seu negócio.'
              : 'Comece a organizar o seu negócio.'}
          </p>

          {error && <div className="alert">{error}</div>}

          <form onSubmit={handleAuthentication}>
            {authMode === 'register' && (
              <label>
                Nome completo
                <input
                  required
                  minLength={2}
                  maxLength={160}
                  value={fullName}
                  onChange={(event) => setFullName(event.target.value)}
                  placeholder="O seu nome"
                />
              </label>
            )}

            <label>
              Email
              <input
                required
                type="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="nome@empresa.ao"
              />
            </label>

            <label>
              Palavra-passe
              <input
                required
                type="password"
                minLength={authMode === 'register' ? 12 : 1}
                maxLength={128}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder={
                  authMode === 'register'
                    ? 'Mínimo de 12 caracteres'
                    : 'A sua palavra-passe'
                }
              />
            </label>

            <button type="submit" disabled={loading}>
              {loading
                ? 'A processar...'
                : authMode === 'login'
                  ? 'Entrar'
                  : 'Criar conta'}
            </button>
          </form>

          <p className="auth-switch">
            {authMode === 'login'
              ? 'Ainda não tem conta?'
              : 'Já tem uma conta?'}{' '}
            <button
              type="button"
              className="text-button"
              onClick={() => {
                setAuthMode(authMode === 'login' ? 'register' : 'login')
                setError('')
              }}
            >
              {authMode === 'login' ? 'Criar conta' : 'Entrar'}
            </button>
          </p>
        </div>
      </div>
    )
  }

  // Ecrã de carregamento das organizações.
  if (organizationLoading) {
    return (
      <div className="auth-shell">
        <div className="auth-card">
          <p className="empty">A carregar as suas empresas...</p>
        </div>
      </div>
    )
  }

  // Ecrã de criação da primeira organização.
  if (organizations.length === 0) {
    return (
      <div className="auth-shell">
        <div className="auth-card">
          <div className="brand auth-brand">
            <div className="brand-mark">K</div>
            <div>
              <strong>KwanzaFlow</strong>
              <small>GESTÃO EMPRESARIAL</small>
            </div>
          </div>

          <p className="eyebrow">PRIMEIRA CONFIGURAÇÃO</p>
          <h1>Registe a sua empresa</h1>
          <p className="muted">
            A empresa será o espaço de gestão dos seus produtos e operações.
          </p>

          {error && <div className="alert">{error}</div>}

          <form onSubmit={handleCreateOrganization}>
            <label>
              Nome da empresa
              <input
                required
                minLength={2}
                maxLength={160}
                value={organizationName}
                onChange={(event) => {
                  setOrganizationName(event.target.value)
                  setOrganizationSlug(slugify(event.target.value))
                }}
                placeholder="Ex.: Mercado Central"
              />
            </label>

            <label>
              Identificador da empresa
              <input
                required
                minLength={3}
                maxLength={100}
                pattern="[a-z0-9]+(-[a-z0-9]+)*"
                value={organizationSlug}
                onChange={(event) =>
                  setOrganizationSlug(event.target.value)
                }
                placeholder="mercado-central"
              />
            </label>

            <label>
              NIF (opcional)
              <input
                maxLength={30}
                value={organizationNif}
                onChange={(event) => setOrganizationNif(event.target.value)}
                placeholder="Número de identificação fiscal"
              />
            </label>

            <button type="submit" disabled={loading}>
              {loading ? 'A criar...' : 'Criar empresa'}
            </button>
          </form>

          <p className="auth-switch">
            Sessão iniciada como {session.user.email}{' '}
            <button
              type="button"
              className="text-button"
              onClick={handleLogout}
            >
              Terminar sessão
            </button>
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">K</div>
          <div>
            <strong>KwanzaFlow</strong>
            <small>GESTÃO EMPRESARIAL</small>
          </div>
        </div>

        <div className="nav-label">MENU PRINCIPAL</div>

        <a className="nav active">
          <LayoutDashboard size={18} />
          Visão geral
        </a>

        <a className="nav">
          <Package size={18} />
          Produtos
        </a>

        <a className="nav">
          <ShoppingCart size={18} />
          Vendas <span>Em breve</span>
        </a>

        <a className="nav">
          <ReceiptText size={18} />
          Despesas <span>Em breve</span>
        </a>

        <div className="sidebar-bottom">
          <div className="avatar">
            {session.user.full_name.slice(0, 2).toUpperCase()}
          </div>
          <div className="user-info">
            <strong>{session.user.full_name}</strong>
            <small>{session.user.email}</small>
          </div>
          <button
            type="button"
            className="logout-button"
            onClick={handleLogout}
            title="Terminar sessão"
            aria-label="Terminar sessão"
          >
            <LogOut size={17} />
          </button>
        </div>
      </aside>

      <main className="main">
        <header>
          <div>
            <p className="eyebrow">PAINEL DE CONTROLO</p>
            <h1>Visão geral</h1>
            <p className="muted">
              Acompanhe o seu negócio num só lugar.
            </p>
          </div>

          <div className="date-pill">AO · Kz</div>
        </header>

        {error && <div className="alert">{error}</div>}

        <section className="organization-bar">
    <div>
      <Building2 size={19} />
      <span>Empresa activa</span>
    </div>

    <select
      value={organization?.id ?? ''}
      onChange={(event) => {
        const selected = organizations.find(
          (item) => item.id === Number(event.target.value),
        )
        setEditingProduct(null)
        setOrganization(selected ?? null)
      }}
      aria-label="Seleccionar empresa"
    >
      {organizations.map((item) => (
        <option key={item.id} value={item.id}>
          {item.name}
        </option>
      ))}
    </select>

    <button
      type="button"
      className="text-button"
      onClick={() => setShowOrganizationForm((current) => !current)}
    >
      <Plus size={15} />
      Nova empresa
    </button>
  </section>

  {showOrganizationForm && (
    <section className="panel form-panel organization-form">
      <div className="panel-heading">
        <div>
          <h2>Registar nova empresa</h2>
          <p>Adicione outra organização à sua conta.</p>
        </div>

        <button
          type="button"
          className="text-button"
          onClick={() => setShowOrganizationForm(false)}
        >
          Cancelar
        </button>
      </div>

      <form onSubmit={handleCreateOrganization}>
        <label>
          Nome da empresa
          <input
            required
            minLength={2}
            maxLength={160}
            value={organizationName}
            onChange={(event) => {
              setOrganizationName(event.target.value)
              setOrganizationSlug(slugify(event.target.value))
            }}
            placeholder="Ex.: Empresa Teste 2"
          />
        </label>

        <label>
          Identificador da empresa
          <input
            required
            minLength={3}
            maxLength={100}
            pattern="[a-z0-9]+(-[a-z0-9]+)*"
            value={organizationSlug}
            onChange={(event) => setOrganizationSlug(event.target.value)}
            placeholder="empresa-teste-2"
          />
        </label>

        <label>
          NIF (opcional)
          <input
            maxLength={30}
            value={organizationNif}
            onChange={(event) => setOrganizationNif(event.target.value)}
            placeholder="Número de identificação fiscal"
          />
        </label>

        <button type="submit" disabled={loading}>
          {loading ? 'A criar...' : 'Criar empresa'}
        </button>
      </form>
    </section>
  )}

        <section className="stats">
          <article className="stat">
            <div className="stat-top">
              <span>Produtos registados</span>
              <Package />
            </div>
            <strong>{products.length}</strong>
            <small>Itens no catálogo</small>
          </article>

          <article className="stat">
            <div className="stat-top">
              <span>Valor em stock</span>
              <CircleDollarSign />
            </div>
            <strong>{money(inventoryValue)}</strong>
            <small>Com base no preço de venda</small>
          </article>

          <article className="stat">
            <div className="stat-top">
              <span>Stock baixo</span>
              <Activity />
            </div>
            <strong>{lowStock}</strong>
            <small>Produtos com 5 ou menos unidades</small>
          </article>
        </section>

        <section className="content-grid">
          <article className="panel">
            <div className="panel-heading">
              <div>
                <h2>Os seus produtos</h2>
                <p>Catálogo e disponibilidade actual</p>
              </div>
              <span className="count">{products.length} itens</span>
            </div>

            {productsLoading ? (
              <p className="empty">A carregar produtos...</p>
            ) : products.length === 0 ? (
              <p className="empty">
                Ainda não existem produtos nesta empresa.
              </p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>PRODUTO</th>
                      <th>PREÇO</th>
                      <th>QUANTIDADE</th>
                      <th>ESTADO</th>
                      <th>ACÇÕES</th>
                    </tr>
                  </thead>
                  <tbody>
                    {products.map((product) => (
                      <tr key={product.id}>
                        <td>
                          <strong>{product.name}</strong>
                          <small>
                            {product.sku || `SKU-${product.id}`}
                          </small>
                        </td>
                        <td>{money(Number(product.price))}</td>
                        <td>{product.stock_quantity}</td>
                        <td>
                          <span
                            className={
                              product.stock_quantity <= 5
                                ? 'status warn'
                                : 'status'
                            }
                          >
                            {product.stock_quantity <= 5
                              ? 'Stock baixo'
                              : 'Disponível'}
                          </span>
                        </td>
                        <td>
                          <button
                            type="button"
                            className="text-button"
                            onClick={() => {
                              setEditingProduct(product)
                              setEditName(product.name)
                              setEditPrice(product.price)
                              setError('')
                            }}
                            aria-label={`Editar ${product.name}`}
                          >
                            <Pencil size={14} />
                            Editar
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </article>

          <article className="panel form-panel">
            <div className="panel-heading">
              <div>
                <h2>{editingProduct ? 'Editar produto' : 'Novo produto'}</h2>
                <p>
                  {editingProduct
                    ? 'Actualizar os dados do produto'
                    : 'Adicionar ao catálogo da empresa'}
                </p>
              </div>
              {editingProduct ? (
                <button
                  type="button"
                  className="text-button form-cancel"
                  onClick={() => setEditingProduct(null)}
                >
                  Cancelar
                </button>
              ) : (
                <div className="plus">
                  <Plus size={18} />
                </div>
              )}
            </div>

            {editingProduct ? (
              <form onSubmit={handleUpdateProduct}>
                <label>
                  Nome do produto
                  <input
                    required
                    minLength={2}
                    maxLength={120}
                    value={editName}
                    onChange={(event) => setEditName(event.target.value)}
                  />
                </label>

                <label>
                  Preço de venda (Kz)
                  <input
                    required
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={editPrice}
                    onChange={(event) => setEditPrice(event.target.value)}
                  />
                </label>

                <button type="submit" disabled={loading}>
                  <Pencil size={16} />
                  {loading ? 'A actualizar...' : 'Guardar alterações'}
                </button>
              </form>
            ) : (
              <form onSubmit={handleAddProduct}>
              <label>
                Nome do produto
                <input
                  required
                  minLength={2}
                  maxLength={120}
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  placeholder="Ex.: Arroz 5 kg"
                />
              </label>

              <label>
                Preço de venda (Kz)
                <input
                  required
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={price}
                  onChange={(event) => setPrice(event.target.value)}
                  placeholder="4500"
                />
              </label>

              <label>
                Quantidade em stock
                <input
                  required
                  type="number"
                  min="0"
                  step="1"
                  value={stock}
                  onChange={(event) => setStock(event.target.value)}
                />
              </label>

              <button type="submit" disabled={loading || productsLoading}>
                <Plus size={17} />
                {loading ? 'A guardar...' : 'Guardar produto'}
              </button>
              </form>
            )}
          </article>
        </section>

        <footer>
          <span>KwanzaFlow · Gestão empresarial</span>
          <span>
            <ArrowUpRight size={14} />
            Feito para negócios angolanos
          </span>
        </footer>
      </main>
    </div>
  )
}
