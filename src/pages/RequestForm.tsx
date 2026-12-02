// src/pages/RequestForm.tsx
import React, { useState, useEffect } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import type { Area, PickupRequest } from '../types'
import { apiFetch } from '../lib/api'
import { useToast } from '../lib/toast'
import { haptics } from '../lib/haptics'
import { IconPlus } from '../components/Icons'
import { Button } from '../components/ui/Button'

export const RequestForm: React.FC = () => {
  const navigate = useNavigate()
  const toast = useToast()
  const [areas, setAreas] = useState<Area[]>([])
  const [selectedArea, setSelectedArea] = useState<string>('')
  const [customLocation, setCustomLocation] = useState<string>('')
  const [description, setDescription] = useState<string>('')
  const [loadingAreas, setLoadingAreas] = useState<boolean>(true)
  const [submitting, setSubmitting] = useState<boolean>(false)
  const [error, setError] = useState<string>('')

  useEffect(() => {
    let active = true
    apiFetch<Area[]>('/api/areas?limit=100')
      .then(data => {
        if (active) {
          setAreas(data)
          if (data.length > 0) {
            setSelectedArea(String(data[0].id))
          } else {
            setSelectedArea('custom')
          }
        }
      })
      .catch(err => {
        if (active) {
          const msg = err instanceof Error ? err.message : 'Failed to load service areas'
          setError(msg)
          toast.error(msg)
        }
      })
      .finally(() => {
        if (active) setLoadingAreas(false)
      })
    return () => {
      active = false
    }
  }, [toast])

  const isCustom = selectedArea === 'custom'
  const canSubmit = isCustom ? customLocation.trim().length > 0 : Number(selectedArea) > 0

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!canSubmit) {
      const msg = isCustom ? 'Please enter your location' : 'Please select a service area'
      setError(msg)
      toast.warning(msg)
      return
    }
    setError('')
    setSubmitting(true)
    try {
      const payload = isCustom
        ? {
            custom_location: customLocation.trim(),
            description: description.trim() || null,
          }
        : {
            area_id: Number(selectedArea),
            description: description.trim() || null,
          }
      await apiFetch<PickupRequest>('/api/pickup-requests', {
        method: 'POST',
        body: JSON.stringify(payload),
      })
      haptics.success()
      toast.success('Pickup request submitted successfully!')
      navigate('/requests')
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Failed to create request'
      setError(msg)
      haptics.error()
      toast.error(msg)
    } finally {
      setSubmitting(false)
    }
  }

  if (loadingAreas) {
    return (
      <div style={{ maxWidth: 600 }}>
        <div className="table-card" style={{ padding: 28 }}>
          <div className="skeleton-box" style={{ width: '40%', height: 24, marginBottom: 20 }} />
          <div className="skeleton-box" style={{ width: '100%', height: 42, marginBottom: 16 }} />
          <div className="skeleton-box" style={{ width: '100%', height: 96, marginBottom: 24 }} />
          <div className="skeleton-box" style={{ width: '30%', height: 40, marginLeft: 'auto' }} />
        </div>
      </div>
    )
  }

  return (
    <div style={{ maxWidth: 600 }}>
      <div className="table-card" style={{ padding: 28 }}>
        <h3 style={{ fontSize: 16, fontWeight: 700, marginBottom: 20 }}>Create Pickup Request</h3>
        {error && <div className="alert error">⚠ {error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="new-req-area">Service Area</label>
            <select
              id="new-req-area"
              className="form-input form-select"
              value={selectedArea}
              onChange={e => setSelectedArea(e.target.value)}
              required
            >
              {areas.map(a => (
                <option key={a.id} value={String(a.id)}>{a.name}</option>
              ))}
              <option value="custom">+ Add my own location...</option>
            </select>
          </div>

          {isCustom && (
            <div className="form-group">
              <label className="form-label" htmlFor="new-req-custom-location">Custom Location</label>
              <input
                id="new-req-custom-location"
                type="text"
                className="form-input"
                maxLength={100}
                value={customLocation}
                onChange={e => setCustomLocation(e.target.value)}
                placeholder="e.g. Clifton Block 4, Karachi or Westside Market"
                required
              />
            </div>
          )}

          <div className="form-group">
            <label className="form-label" htmlFor="new-req-desc">Items Description</label>
            <textarea
              id="new-req-desc"
              className="form-input"
              rows={4}
              value={description}
              onChange={e => setDescription(e.target.value)}
              placeholder="e.g. 2 laptop batteries, 1 broken CRT monitor, 3 desktop towers"
              style={{ resize: 'vertical' }}
            />
          </div>

          <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end', marginTop: 24, alignItems: 'center' }}>
            <Link to="/requests" className="btn btn-ghost" style={{ textDecoration: 'none' }}>
              Cancel
            </Link>
            <Button
              id="submit-pickup-request"
              type="submit"
              variant="primary"
              size="md"
              loading={submitting}
              disabled={!canSubmit}
            >
              <IconPlus />
              Submit Request
            </Button>
          </div>
        </form>
      </div>
    </div>
  )
}
