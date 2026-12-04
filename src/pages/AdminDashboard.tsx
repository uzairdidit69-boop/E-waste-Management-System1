// src/pages/AdminDashboard.tsx
import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import type { AdminOverviewResponse, RequestStatus, Role, User } from '../types'
import { useAuth } from '../context/useAuth'
import { apiFetch } from '../lib/api'
import { useToast } from '../lib/toast'
import { haptics } from '../lib/haptics'
import { IconMap, IconPackage, IconRecycle } from '../components/Icons'
import { Button } from '../components/ui/Button'

type AdminTab = 'operations' | 'users' | 'areas'

export const AdminDashboard: React.FC = () => {
  const { user: currentUser } = useAuth()
  const toast = useToast()

  const [data, setData] = useState<AdminOverviewResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [tab, setTab] = useState<AdminTab>('operations')
  const [statusFilter, setStatusFilter] = useState<'all' | RequestStatus>('all')
  const [roleFilter, setRoleFilter] = useState<'all' | Role>('all')
  const [search, setSearch] = useState('')
  const [togglingUserId, setTogglingUserId] = useState<number | null>(null)

  const loadOverview = async () => {
    setLoading(true)
    setError('')
    try {
      const res = await apiFetch<AdminOverviewResponse>('/api/admin/overview')
      setData(res)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to load admin overview'
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadOverview()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleToggleUserStatus = async (target: User) => {
    setTogglingUserId(target.id)
    try {
      const updated = await apiFetch<User>(`/api/admin/users/${target.id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ is_active: !target.is_active }),
      })
      setData(prev =>
        prev
          ? {
              ...prev,
              users: prev.users.map(u => (u.id === target.id ? updated : u)),
              summary: {
                ...prev.summary,
                active_users: prev.summary.active_users + (updated.is_active ? 1 : -1),
              },
            }
          : prev
      )
      haptics.success()
      toast.success(`${updated.email} is now ${updated.is_active ? 'active' : 'disabled'}`)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to update user status'
      haptics.error()
      toast.error(msg)
    } finally {
      setTogglingUserId(null)
    }
  }

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', padding: '48px 0' }}>
        <span className="spinner" style={{ width: 28, height: 28 }} />
      </div>
    )
  }

  if (!data) {
    return (
      <div className="table-card" style={{ padding: 24 }}>
        {error && <div className="alert error">⚠ {error}</div>}
        <Button variant="primary" size="md" onClick={loadOverview}>
          Retry
        </Button>
      </div>
    )
  }

  const { summary, users, areas, requests } = data
  const areaName = (id: number) => areas.find(a => a.id === id)?.name ?? `Area #${id}`
  const q = search.trim().toLowerCase()

  const filteredRequests = requests.filter(r => {
    if (statusFilter !== 'all' && r.status !== statusFilter) return false
    if (!q) return true
    return (
      String(r.id).includes(q) ||
      areaName(r.area_id).toLowerCase().includes(q) ||
      (r.description ?? '').toLowerCase().includes(q) ||
      (r.requester?.full_name ?? '').toLowerCase().includes(q) ||
      (r.requester?.email ?? '').toLowerCase().includes(q) ||
      (r.collector?.full_name ?? '').toLowerCase().includes(q) ||
      (r.recycler?.institute_name ?? '').toLowerCase().includes(q) ||
      (r.recycler?.registration_number ?? '').toLowerCase().includes(q)
    )
  })

  const filteredUsers = users.filter(u => {
    if (roleFilter !== 'all' && u.role !== roleFilter) return false
    if (!q) return true
    return (
      u.email.toLowerCase().includes(q) ||
      (u.full_name ?? '').toLowerCase().includes(q) ||
      (u.phone_number ?? '').toLowerCase().includes(q) ||
      (u.institute_name ?? '').toLowerCase().includes(q) ||
      (u.registration_number ?? '').toLowerCase().includes(q) ||
      (u.city ?? '').toLowerCase().includes(q)
    )
  })

  return (
    <>
      <div className="section-header" style={{ marginBottom: 16 }}>
        <div>
          <h2 className="section-title" style={{ marginBottom: 4 }}>
            Executive Command Center
          </h2>
          <p style={{ fontSize: 13, color: 'var(--color-text-muted)' }}>
            Full real-time visibility across all pickup operations, users, collectors, recyclers, and service zones.
          </p>
        </div>
        <Button variant="ghost" size="sm" onClick={loadOverview}>
          ↻ Refresh
        </Button>
      </div>

      {error && <div className="alert error">⚠ {error}</div>}

      {/* Executive KPI Grid */}
      <div className="stats-grid" style={{ marginBottom: 24 }}>
        <div className="stat-card">
          <div className="stat-icon green"><IconPackage /></div>
          <div className="stat-info">
            <div className="stat-value">{summary.total_requests}</div>
            <div className="stat-label">
              Total Requests · {summary.completion_rate}% completion
            </div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon orange">
            <span style={{ fontWeight: 700, fontSize: 15 }}>!</span>
          </div>
          <div className="stat-info">
            <div className="stat-value">
              {summary.pending_requests} / {summary.accepted_requests}
            </div>
            <div className="stat-label">Pending / Active Pickups</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon green"><IconRecycle /></div>
          <div className="stat-info">
            <div className="stat-value">{summary.total_users}</div>
            <div className="stat-label">
              Users ({summary.requesters_count} Req · {summary.collectors_count} Col · {summary.recyclers_count} Rec)
            </div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon midnight"><IconMap /></div>
          <div className="stat-info">
            <div className="stat-value">{summary.total_areas}</div>
            <div className="stat-label">
              Service Areas · {summary.active_users} active accounts
            </div>
          </div>
        </div>
      </div>

      {/* Tabs & Search Controls */}
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          gap: 12,
          alignItems: 'center',
          justifyContent: 'space-between',
          marginBottom: 16,
        }}
      >
        <div style={{ display: 'inline-flex', gap: 8, flexWrap: 'wrap' }}>
          <Button
            variant={tab === 'operations' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setTab('operations')}
          >
            Operations ({requests.length})
          </Button>
          <Button
            variant={tab === 'users' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setTab('users')}
          >
            Users Directory ({users.length})
          </Button>
          <Button
            variant={tab === 'areas' ? 'primary' : 'ghost'}
            size="sm"
            onClick={() => setTab('areas')}
          >
            Service Areas ({areas.length})
          </Button>
        </div>

        <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
          {tab === 'operations' && (
            <select
              aria-label="Filter requests by status"
              className="form-input form-select"
              style={{ width: 150, padding: '6px 10px', fontSize: 13 }}
              value={statusFilter}
              onChange={e => setStatusFilter(e.target.value as 'all' | RequestStatus)}
            >
              <option value="all">All Statuses</option>
              <option value="pending">Pending</option>
              <option value="accepted">Accepted</option>
              <option value="completed">Completed</option>
              <option value="cancelled">Cancelled</option>
            </select>
          )}
          {tab === 'users' && (
            <select
              aria-label="Filter users by role"
              className="form-input form-select"
              style={{ width: 150, padding: '6px 10px', fontSize: 13 }}
              value={roleFilter}
              onChange={e => setRoleFilter(e.target.value as 'all' | Role)}
            >
              <option value="all">All Roles</option>
              <option value="requester">Requesters</option>
              <option value="collector">Collectors</option>
              <option value="recycler">Recyclers</option>
              <option value="admin">Admins</option>
            </select>
          )}
          {tab !== 'areas' && (
            <input
              type="search"
              className="form-input"
              style={{ width: 220, padding: '6px 12px', fontSize: 13 }}
              placeholder="Search name, email, reg #..."
              value={search}
              onChange={e => setSearch(e.target.value)}
            />
          )}
        </div>
      </div>

      {/* Tab 1: All Pickup Operations */}
      {tab === 'operations' && (
        <div className="table-card" style={{ overflowX: 'auto' }}>
          {filteredRequests.length === 0 ? (
            <div className="empty-state">
              <IconPackage />
              <h3>No matching requests</h3>
              <p>Try clearing your search or status filter.</p>
            </div>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>#ID</th>
                  <th>Area</th>
                  <th>Status</th>
                  <th>Requester</th>
                  <th>Collector</th>
                  <th>Recycler</th>
                  <th>Requested</th>
                  <th>Inspect</th>
                </tr>
              </thead>
              <tbody>
                {filteredRequests.map(r => (
                  <tr key={r.id}>
                    <td style={{ fontWeight: 700 }}>#{r.id}</td>
                    <td>{areaName(r.area_id)}</td>
                    <td><span className={`badge ${r.status}`}>{r.status}</span></td>
                    <td style={{ fontSize: 13 }}>
                      <div style={{ fontWeight: 600 }}>{r.requester?.full_name ?? r.requester?.email ?? '—'}</div>
                      <div style={{ color: 'var(--color-text-muted)' }}>{r.requester?.phone_number ?? '—'}</div>
                      <div style={{ color: 'var(--color-text-muted)' }}>
                        {[r.requester?.address, r.requester?.city].filter(Boolean).join(', ') || '—'}
                      </div>
                    </td>
                    <td style={{ fontSize: 13 }}>
                      {r.collector ? (
                        <>
                          <div style={{ fontWeight: 600 }}>{r.collector.full_name ?? `Collector #${r.collector.user_id}`}</div>
                          <div style={{ color: 'var(--color-text-muted)' }}>{r.collector.phone_number ?? '—'}</div>
                          <div style={{ color: 'var(--color-text-muted)' }}>{r.collector.vehicle_info ?? '—'}</div>
                        </>
                      ) : (
                        <span style={{ color: 'var(--color-text-muted)' }}>Not assigned yet</span>
                      )}
                    </td>
                    <td style={{ fontSize: 13 }}>
                      {r.recycler ? (
                        <>
                          <div style={{ fontWeight: 600 }}>{r.recycler.institute_name ?? '—'}</div>
                          <div style={{ color: 'var(--color-text-muted)' }}>{r.recycler.registration_number ?? '—'}</div>
                          <div style={{ color: 'var(--color-text-muted)' }}>{r.recycler.contact_phone ?? '—'}</div>
                        </>
                      ) : (
                        <span style={{ color: 'var(--color-text-muted)' }}>Not assigned yet</span>
                      )}
                    </td>
                    <td style={{ color: 'var(--color-text-muted)', fontSize: 13 }}>
                      {new Date(r.requested_at).toLocaleDateString()}
                    </td>
                    <td>
                      <Link
                        to={`/requests/${r.id}`}
                        className="btn btn-ghost btn-sm"
                        style={{ textDecoration: 'none' }}
                      >
                        Details
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* Tab 2: Users Directory */}
      {tab === 'users' && (
        <div className="table-card" style={{ overflowX: 'auto' }}>
          <table>
            <thead>
              <tr>
                <th>#ID</th>
                <th>Identity</th>
                <th>Role</th>
                <th>Contact & Location</th>
                <th>Role Details (Vehicle / Reg #)</th>
                <th>Status</th>
                <th>Control</th>
              </tr>
            </thead>
            <tbody>
              {filteredUsers.map(u => (
                <tr key={u.id}>
                  <td style={{ color: 'var(--color-text-muted)' }}>#{u.id}</td>
                  <td style={{ fontSize: 13 }}>
                    <div style={{ fontWeight: 600 }}>{u.full_name || u.institute_name || '—'}</div>
                    <div style={{ color: 'var(--color-text-muted)' }}>{u.email}</div>
                  </td>
                  <td><span className="badge accepted">{u.role}</span></td>
                  <td style={{ fontSize: 13 }}>
                    <div>{u.phone_number || u.contact_phone || '—'}</div>
                    <div style={{ color: 'var(--color-text-muted)' }}>
                      {[u.address || u.institute_address, u.city].filter(Boolean).join(', ') || '—'}
                    </div>
                  </td>
                  <td style={{ fontSize: 13, color: 'var(--color-text-muted)' }}>
                    {u.role === 'collector' && (
                      <>
                        <div>{u.vehicle_info || 'No vehicle'}</div>
                        <div>{u.employee_or_license_number || ''}</div>
                      </>
                    )}
                    {u.role === 'recycler' && (
                      <>
                        <div style={{ fontWeight: 600, color: 'var(--color-text)' }}>
                          {u.registration_number || '—'}
                        </div>
                        <div>{u.accreditation_or_license_details || ''}</div>
                      </>
                    )}
                    {(u.role === 'requester' || u.role === 'admin') && '—'}
                  </td>
                  <td>
                    <span className={`badge ${u.is_active ? 'completed' : 'cancelled'}`}>
                      {u.is_active ? 'active' : 'disabled'}
                    </span>
                  </td>
                  <td>
                    {u.id !== currentUser?.id ? (
                      <Button
                        variant={u.is_active ? 'ghost' : 'primary'}
                        size="sm"
                        loading={togglingUserId === u.id}
                        onClick={() => handleToggleUserStatus(u)}
                      >
                        {u.is_active ? 'Disable' : 'Activate'}
                      </Button>
                    ) : (
                      <span style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>Current Admin</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 3: Service Areas Breakdown */}
      {tab === 'areas' && (
        <div className="table-card" style={{ overflowX: 'auto' }}>
          <div style={{ padding: '14px 22px', display: 'flex', justifyContent: 'flex-end', borderBottom: '1px solid var(--color-border)' }}>
            <Link to="/areas" className="btn btn-primary btn-sm" style={{ textDecoration: 'none' }}>
              Manage Areas →
            </Link>
          </div>
          <table>
            <thead>
              <tr>
                <th>#ID</th>
                <th>Area Name</th>
                <th>Description</th>
                <th>Total</th>
                <th>Pending</th>
                <th>Accepted</th>
                <th>Completed</th>
              </tr>
            </thead>
            <tbody>
              {areas.map(a => (
                <tr key={a.id}>
                  <td style={{ color: 'var(--color-text-muted)' }}>#{a.id}</td>
                  <td style={{ fontWeight: 600 }}>{a.name}</td>
                  <td style={{ color: 'var(--color-text-muted)' }}>{a.description ?? '—'}</td>
                  <td style={{ fontWeight: 700 }}>{a.total_requests}</td>
                  <td>{a.pending_requests}</td>
                  <td>{a.accepted_requests}</td>
                  <td>{a.completed_requests}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
