// src/pages/RequestDetail.tsx
import React, { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import type { Area, PickupRequest, RecyclerInfo, RequestStatus } from '../types'
import { useAuth } from '../context/useAuth'
import { apiFetch } from '../lib/api'
import { useToast } from '../lib/toast'
import { haptics } from '../lib/haptics'
import { Button } from '../components/ui/Button'

export const RequestDetail: React.FC = () => {
  const { id } = useParams<{ id: string }>()
  const { user } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const [request, setRequest] = useState<PickupRequest | null>(null)
  const [areas, setAreas] = useState<Area[]>([])
  const [recyclers, setRecyclers] = useState<RecyclerInfo[]>([])
  const [selectedRecyclerId, setSelectedRecyclerId] = useState<string>('')
  const [loading, setLoading] = useState(true)
  const [updating, setUpdating] = useState(false)
  const [error, setError] = useState('')

  const canAcceptOrComplete = user?.role === 'collector' || user?.role === 'admin'
  const canCancel = user?.role === 'requester' || user?.role === 'admin'
  const canDelete = user?.role === 'admin'

  useEffect(() => {
    let active = true
    const load = async () => {
      try {
        const [reqData, areaData, recyclerData] = await Promise.all([
          apiFetch<PickupRequest>(`/api/pickup-requests/${id}`),
          apiFetch<Area[]>('/api/areas?limit=100'),
          canAcceptOrComplete ? apiFetch<RecyclerInfo[]>('/api/recyclers?limit=100') : Promise.resolve([]),
        ])
        if (!active) return
        setRequest(reqData)
        setAreas(areaData)
        setRecyclers(recyclerData)
        if (reqData.recycler_id) {
          setSelectedRecyclerId(String(reqData.recycler_id))
        } else if (recyclerData.length > 0) {
          setSelectedRecyclerId(String(recyclerData[0].id))
        }
      } catch (err: unknown) {
        if (!active) return
        const msg = err instanceof Error ? err.message : 'Failed to load pickup request'
        setError(msg)
        toast.error(msg)
      } finally {
        if (active) setLoading(false)
      }
    }
    void load()
    return () => {
      active = false
    }
  }, [id, canAcceptOrComplete, toast])

  const areaName = (areaId: number) => areas.find(a => a.id === areaId)?.name ?? `Area #${areaId}`

  const handleStatusChange = async (status: RequestStatus) => {
    if (!request) return
    setUpdating(true)
    setError('')
    try {
      const payload: { status: RequestStatus; recycler_id?: number } = { status }
      if (status === 'completed' && selectedRecyclerId) {
        payload.recycler_id = Number(selectedRecyclerId)
      }
      const updated = await apiFetch<PickupRequest>(`/api/pickup-requests/${request.id}`, {
        method: 'PATCH',
        body: JSON.stringify(payload),
      })
      setRequest(updated)
      haptics.success()
      toast.success(`Request #${request.id} marked as ${status}`)
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to update request'
      setError(msg)
      haptics.error()
      toast.error(msg)
    } finally {
      setUpdating(false)
    }
  }

  const handleDelete = async () => {
    if (!request) return
    haptics.warning()
    if (!window.confirm('Are you sure you want to delete this pickup request?')) return
    setUpdating(true)
    try {
      await apiFetch(`/api/pickup-requests/${request.id}`, { method: 'DELETE' })
      haptics.success()
      toast.success(`Request #${request.id} deleted`)
      navigate('/requests')
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to delete request'
      setError(msg)
      haptics.error()
      toast.error(msg)
      setUpdating(false)
    }
  }

  if (loading) {
    return (
      <div className="table-card" style={{ padding: 28 }}>
        <div className="skeleton-box" style={{ width: '35%', height: 26, marginBottom: 16 }} />
        <div className="skeleton-box" style={{ width: '100%', height: 120 }} />
      </div>
    )
  }

  if (!request) {
    return (
      <div className="table-card" style={{ padding: 28 }}>
        {error && <div className="alert error">⚠ {error}</div>}
        <Link to="/requests" className="btn btn-ghost" style={{ textDecoration: 'none' }}>
          ← Back to Pickup Requests
        </Link>
      </div>
    )
  }

  const requester = request.requester
  const collector = request.collector
  const recycler = request.recycler

  return (
    <>
      <div className="section-header" style={{ flexWrap: 'wrap', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <Link to="/requests" className="btn btn-ghost btn-sm" style={{ textDecoration: 'none' }}>
            ← Back
          </Link>
          <h2 className="section-title" style={{ margin: 0 }}>
            Pickup Request #{request.id}
          </h2>
          <span className={`badge ${request.status}`}>{request.status}</span>
        </div>
      </div>

      {error && <div className="alert error">⚠ {error}</div>}

      <div className="table-card" style={{ padding: 24, marginBottom: 20 }}>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))',
            gap: 16,
          }}
        >
          <div>
            <div style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>Service Area</div>
            <div style={{ fontWeight: 600 }}>{areaName(request.area_id)}</div>
          </div>
          <div>
            <div style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>Requested At</div>
            <div style={{ fontWeight: 600 }}>{new Date(request.requested_at).toLocaleString()}</div>
          </div>
          {request.completed_at && (
            <div>
              <div style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>Completed At</div>
              <div style={{ fontWeight: 600 }}>{new Date(request.completed_at).toLocaleString()}</div>
            </div>
          )}
          <div style={{ gridColumn: '1 / -1' }}>
            <div style={{ fontSize: 12, color: 'var(--color-text-muted)' }}>Items Description</div>
            <div style={{ marginTop: 4 }}>{request.description ?? 'No description provided'}</div>
          </div>
        </div>
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
          gap: 16,
          marginBottom: 20,
        }}
      >
        {/* Requester Section */}
        <div className="table-card" style={{ padding: 20 }}>
          <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 12 }}>Requester</h3>
          {requester ? (
            <div style={{ display: 'grid', gap: 8, fontSize: 14 }}>
              <div><strong>Name:</strong> {requester.full_name ?? '—'}</div>
              <div><strong>Phone:</strong> {requester.phone_number ?? 'Hidden / Not provided'}</div>
              <div>
                <strong>Address / City:</strong>{' '}
                {[requester.address, requester.city].filter(Boolean).join(', ') || 'Hidden / Not provided'}
              </div>
              <div><strong>Email:</strong> {requester.email ?? '—'}</div>
            </div>
          ) : (
            <div style={{ color: 'var(--color-text-muted)', fontSize: 14 }}>Not available</div>
          )}
        </div>

        {/* Collector Section */}
        <div className="table-card" style={{ padding: 20 }}>
          <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 12 }}>Collector</h3>
          {collector ? (
            <div style={{ display: 'grid', gap: 8, fontSize: 14 }}>
              <div><strong>Name:</strong> {collector.full_name ?? '—'}</div>
              <div><strong>Role:</strong> {collector.role}</div>
              <div><strong>User ID:</strong> #{collector.user_id}</div>
              <div><strong>Phone:</strong> {collector.phone_number ?? '—'}</div>
              <div><strong>Vehicle:</strong> {collector.vehicle_info ?? 'Not provided'}</div>
              {collector.employee_or_license_number && (
                <div><strong>License / ID:</strong> {collector.employee_or_license_number}</div>
              )}
            </div>
          ) : (
            <div style={{ color: 'var(--color-text-muted)', fontSize: 14 }}>Not assigned yet</div>
          )}
        </div>

        {/* Recycler Section */}
        <div className="table-card" style={{ padding: 20 }}>
          <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 12 }}>Recycler</h3>
          {recycler ? (
            <div style={{ display: 'grid', gap: 8, fontSize: 14 }}>
              <div><strong>Institute:</strong> {recycler.institute_name ?? '—'}</div>
              <div><strong>Registration No.:</strong> {recycler.registration_number ?? '—'}</div>
              <div><strong>Address:</strong> {recycler.institute_address ?? '—'}</div>
              <div><strong>Phone:</strong> {recycler.contact_phone ?? '—'}</div>
              <div>
                <strong>Details:</strong>{' '}
                {[recycler.accreditation_or_license_details, recycler.description]
                  .filter(Boolean)
                  .join(' — ') || '—'}
              </div>
            </div>
          ) : (
            <div style={{ color: 'var(--color-text-muted)', fontSize: 14 }}>Not assigned yet</div>
          )}
        </div>
      </div>

      {/* Actions */}
      {(canAcceptOrComplete || canCancel || canDelete) && (
        <div className="table-card" style={{ padding: 20, display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center' }}>
          {canAcceptOrComplete && request.status === 'pending' && (
            <Button
              variant="primary"
              size="md"
              loading={updating}
              onClick={() => handleStatusChange('accepted')}
            >
              Accept Request
            </Button>
          )}

          {canAcceptOrComplete && request.status === 'accepted' && (
            <>
              <div style={{ minWidth: 240, flex: '1 1 240px' }}>
                <label className="form-label" htmlFor="detail-recycler-select" style={{ marginBottom: 4 }}>
                  Select Recycler for Completion
                </label>
                <select
                  id="detail-recycler-select"
                  className="form-input form-select"
                  value={selectedRecyclerId}
                  onChange={e => setSelectedRecyclerId(e.target.value)}
                >
                  <option value="">No recycler selected</option>
                  {recyclers.map(rec => (
                    <option key={rec.id} value={String(rec.id)}>
                      {rec.institute_name || `Recycler #${rec.id}`}
                      {rec.registration_number ? ` (${rec.registration_number})` : ''}
                    </option>
                  ))}
                </select>
              </div>
              <Button
                variant="primary"
                size="md"
                loading={updating}
                onClick={() => handleStatusChange('completed')}
              >
                Mark Completed
              </Button>
            </>
          )}

          {canCancel && (request.status === 'pending' || (user?.role === 'admin' && request.status === 'accepted')) && (
            <Button
              variant="ghost"
              size="md"
              style={{ color: 'var(--color-danger)' }}
              disabled={updating}
              onClick={() => handleStatusChange('cancelled')}
            >
              Cancel Request
            </Button>
          )}

          {canDelete && (
            <Button
              variant="danger"
              size="md"
              loading={updating}
              onClick={handleDelete}
            >
              Delete Request
            </Button>
          )}
        </div>
      )}
    </>
  )
}
