// src/pages/RegisterPage.tsx
import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/useAuth'
import { useToast } from '../lib/toast'
import type { RegisterPayload, Role } from '../types'
import { IconRecycle } from '../components/Icons'
import { Button } from '../components/ui/Button'

const PHONE_REGEX = /^\+?\d{10,15}$/

export const RegisterPage: React.FC = () => {
  const { register } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>('requester')

  // Requester & Collector fields
  const [fullName, setFullName] = useState('')
  const [phoneNumber, setPhoneNumber] = useState('')
  const [address, setAddress] = useState('')
  const [city, setCity] = useState('')

  // Collector optional fields
  const [vehicleInfo, setVehicleInfo] = useState('')
  const [employeeLicense, setEmployeeLicense] = useState('')

  // Recycler fields
  const [instituteName, setInstituteName] = useState('')
  const [registrationNumber, setRegistrationNumber] = useState('')
  const [instituteAddress, setInstituteAddress] = useState('')
  const [contactPhone, setContactPhone] = useState('')
  const [accreditation, setAccreditation] = useState('')
  const [description, setDescription] = useState('')

  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const validate = (): string | null => {
    if (password.length < 8) return 'Password must be at least 8 characters.'

    if (role === 'requester') {
      if (!fullName.trim()) return 'Full name is required.'
      if (!PHONE_REGEX.test(phoneNumber.trim())) {
        return 'Phone number must be 10–15 digits (optional leading +).'
      }
      if (!address.trim()) return 'Street address is required.'
      if (!city.trim()) return 'City is required.'
    } else if (role === 'collector') {
      if (!fullName.trim()) return 'Full name is required.'
      if (!PHONE_REGEX.test(phoneNumber.trim())) {
        return 'Phone number must be 10–15 digits (optional leading +).'
      }
    } else if (role === 'recycler') {
      if (!instituteName.trim()) return 'Institute name is required.'
      if (!registrationNumber.trim()) return 'Registration number is required.'
      if (!instituteAddress.trim()) return 'Institute address is required.'
      if (!PHONE_REGEX.test(contactPhone.trim())) {
        return 'Contact phone must be 10–15 digits (optional leading +).'
      }
    }
    return null
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    const validationErr = validate()
    if (validationErr) {
      setError(validationErr)
      toast.warning(validationErr)
      return
    }

    setError('')
    setLoading(true)
    try {
      const payload: RegisterPayload = { email, password, role }
      if (role === 'requester') {
        payload.full_name = fullName.trim()
        payload.phone_number = phoneNumber.trim()
        payload.address = address.trim()
        payload.city = city.trim()
      } else if (role === 'collector') {
        payload.full_name = fullName.trim()
        payload.phone_number = phoneNumber.trim()
        if (vehicleInfo.trim()) payload.vehicle_info = vehicleInfo.trim()
        if (employeeLicense.trim()) payload.employee_or_license_number = employeeLicense.trim()
      } else if (role === 'recycler') {
        payload.institute_name = instituteName.trim()
        payload.registration_number = registrationNumber.trim()
        payload.institute_address = instituteAddress.trim()
        payload.contact_phone = contactPhone.trim()
        if (accreditation.trim()) payload.accreditation_or_license_details = accreditation.trim()
        if (description.trim()) payload.description = description.trim()
      }

      await register(payload)
      toast.success('Account created successfully!')
      navigate('/dashboard', { replace: true })
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Registration failed. Please check inputs.'
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-bg-orb green" />
      <div className="auth-bg-orb blue" />
      <div className="auth-card" style={{ maxWidth: 480 }}>
        <Link to="/" style={{ textDecoration: 'none' }} className="auth-logo">
          <div className="auth-logo-icon">
            <IconRecycle />
          </div>
          <div className="auth-logo-text">
            <h1>EcoTrack</h1>
            <p>E-Waste Management System</p>
          </div>
        </Link>
        <h2 className="auth-heading">Create account</h2>
        <p className="auth-sub">Join the circular electronics network</p>

        {error && <div className="alert error">⚠ {error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="register-email">Email address</label>
            <input
              id="register-email"
              className="form-input"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="register-password">Password</label>
            <input
              id="register-password"
              className="form-input"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Min. 8 characters"
              required
              minLength={8}
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="register-role">Account Role</label>
            <select
              id="register-role"
              className="form-input form-select"
              value={role}
              onChange={(e) => {
                setRole(e.target.value as Role)
                setError('')
              }}
            >
              <option value="requester">Requester (Household / Business Generator)</option>
              <option value="collector">Collector (Logistics & Transport)</option>
              <option value="recycler">Recycler (Certified Processing Facility)</option>
            </select>
          </div>

          {(role === 'requester' || role === 'collector') && (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="register-full-name">Full Name</label>
                <input
                  id="register-full-name"
                  className="form-input"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g. Ayesha Khan"
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="register-phone">Phone Number</label>
                <input
                  id="register-phone"
                  className="form-input"
                  type="tel"
                  value={phoneNumber}
                  onChange={(e) => setPhoneNumber(e.target.value)}
                  placeholder="e.g. +923001234567"
                  required
                />
              </div>
            </>
          )}

          {role === 'requester' && (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="register-address">Pickup Address</label>
                <input
                  id="register-address"
                  className="form-input"
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="House / Street / Suite"
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="register-city">City</label>
                <input
                  id="register-city"
                  className="form-input"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                  placeholder="e.g. Karachi"
                  required
                />
              </div>
            </>
          )}

          {role === 'collector' && (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="register-vehicle">Vehicle Info (optional)</label>
                <input
                  id="register-vehicle"
                  className="form-input"
                  value={vehicleInfo}
                  onChange={(e) => setVehicleInfo(e.target.value)}
                  placeholder="e.g. White Suzuki Pickup (LEA-4821)"
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="register-emp-license">Employee / License No. (optional)</label>
                <input
                  id="register-emp-license"
                  className="form-input"
                  value={employeeLicense}
                  onChange={(e) => setEmployeeLicense(e.target.value)}
                  placeholder="e.g. COL-2026-091"
                />
              </div>
            </>
          )}

          {role === 'recycler' && (
            <>
              <div className="form-group">
                <label className="form-label" htmlFor="register-institute-name">Institute Name</label>
                <input
                  id="register-institute-name"
                  className="form-input"
                  value={instituteName}
                  onChange={(e) => setInstituteName(e.target.value)}
                  placeholder="e.g. GreenCycle Processing Ltd."
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="register-reg-number">Registration Number</label>
                <input
                  id="register-reg-number"
                  className="form-input"
                  value={registrationNumber}
                  onChange={(e) => setRegistrationNumber(e.target.value)}
                  placeholder="e.g. EPA-REC-2026-001"
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="register-institute-address">Institute Address</label>
                <input
                  id="register-institute-address"
                  className="form-input"
                  value={instituteAddress}
                  onChange={(e) => setInstituteAddress(e.target.value)}
                  placeholder="Plot 14, Industrial Estate"
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="register-contact-phone">Contact Phone</label>
                <input
                  id="register-contact-phone"
                  className="form-input"
                  type="tel"
                  value={contactPhone}
                  onChange={(e) => setContactPhone(e.target.value)}
                  placeholder="e.g. +922135550199"
                  required
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="register-accreditation">Accreditation / License Details (optional)</label>
                <input
                  id="register-accreditation"
                  className="form-input"
                  value={accreditation}
                  onChange={(e) => setAccreditation(e.target.value)}
                  placeholder="e.g. ISO 14001 & R2v3 Certified"
                />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="register-desc">Short Description (optional)</label>
                <textarea
                  id="register-desc"
                  className="form-input"
                  rows={2}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Facility capabilities and accepted electronics"
                />
              </div>
            </>
          )}

          <div style={{ marginTop: '16px' }}>
            <Button
              id="register-submit"
              type="submit"
              variant="brand"
              size="lg"
              loading={loading}
              showArrow
              style={{ width: '100%', justifyContent: 'center' }}
            >
              Create account
            </Button>
          </div>
        </form>

        <div className="auth-footer">
          Already have an account?{' '}
          <Link
            to="/login"
            style={{ color: 'var(--color-primary)', fontWeight: 600, textDecoration: 'none' }}
          >
            Sign in
          </Link>
        </div>
      </div>
    </div>
  )
}
