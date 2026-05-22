import { useRef, useState } from 'react'
import { api } from '../api'
import Badge from './Badge'

const ACCEPT = '.jpg,.jpeg,.png,.bmp,.tiff,.webp,.pdf,.mp4,.avi,.mov'
const COUNTRIES = ['', 'USA', 'UK', 'DEU', 'IND', 'UAE', 'AUS', 'CAN', 'FRA', 'JPN']

const TYPE_ICON = {
  image: '🖼',
  pdf: '📄',
  video_frame: '🎬',
}

function getFileType(name) {
  const ext = name.split('.').pop().toLowerCase()
  if (['jpg','jpeg','png','bmp','tiff','webp'].includes(ext)) return 'image'
  if (ext === 'pdf') return 'pdf'
  if (['mp4','avi','mov'].includes(ext)) return 'video_frame'
  return null
}

function fmtSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function FileUpload({ onSubmitted, onClose }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)
  const [file, setFile] = useState(null)
  const [countryCode, setCountryCode] = useState('')
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')

  const pickFile = (f) => {
    if (!f) return
    const type = getFileType(f.name)
    if (!type) { setError(`Unsupported file type: .${f.name.split('.').pop()}`); return }
    setFile(f)
    setResult(null)
    setError('')
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    pickFile(e.dataTransfer.files[0])
  }

  const submit = async () => {
    if (!file) return
    setUploading(true)
    setError('')
    try {
      const cas = await api.submitFile(file, countryCode || null)
      setResult(cas)
      onSubmitted?.()
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  const reset = () => {
    setFile(null)
    setResult(null)
    setError('')
    setCountryCode('')
  }

  return (
    <div className="bg-white border border-gray-300 rounded-xl p-5 space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-sm font-semibold text-gray-900">Submit Validation File</div>
          <div className="text-xs text-gray-500 mt-0.5">Images, PDFs, or video files for vehicle validation</div>
        </div>
        <button onClick={onClose} className="text-gray-600 hover:text-gray-900 text-lg transition-colors">×</button>
      </div>

      {!result ? (
        <>
          {/* Drop zone */}
          <div
            onDragOver={e => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => inputRef.current?.click()}
            className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
              dragging ? 'border-brand-500 bg-brand-500/10' : 'border-gray-300 hover:border-gray-400 hover:bg-gray-200/50'
            }`}
          >
            <input ref={inputRef} type="file" accept={ACCEPT} className="hidden"
              onChange={e => pickFile(e.target.files[0])} />

            {file ? (
              <div className="space-y-2">
                <div className="text-3xl">{TYPE_ICON[getFileType(file.name)]}</div>
                <div className="text-sm font-semibold text-gray-900">{file.name}</div>
                <div className="text-xs text-gray-500">{fmtSize(file.size)} · {getFileType(file.name)}</div>
                <button
                  onClick={e => { e.stopPropagation(); reset() }}
                  className="text-xs text-gray-500 hover:text-red-400 transition-colors"
                >
                  Remove
                </button>
              </div>
            ) : (
              <div className="space-y-2">
                <div className="text-4xl text-gray-600">↑</div>
                <div className="text-sm text-gray-600">Drag & drop a file here, or <span className="text-brand-400">browse</span></div>
                <div className="text-xs text-gray-600">JPG · PNG · PDF · MP4 · AVI · MOV · BMP · TIFF · WEBP</div>
              </div>
            )}
          </div>

          {/* Country selector */}
          <div className="flex items-center gap-3">
            <label className="text-xs text-gray-600 whitespace-nowrap">Country Code</label>
            <select
              value={countryCode}
              onChange={e => setCountryCode(e.target.value)}
              className="flex-1 bg-gray-100 border border-gray-300 text-sm text-gray-900 rounded-lg px-3 py-2 focus:outline-none focus:border-brand-500"
            >
              {COUNTRIES.map(c => <option key={c} value={c}>{c || 'Auto-detect'}</option>)}
            </select>
          </div>

          {error && (
            <div className="bg-red-900/30 border border-red-800 rounded-lg px-3 py-2 text-xs text-red-400">{error}</div>
          )}

          <button
            onClick={submit}
            disabled={!file || uploading}
            className="w-full py-2.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-40 disabled:cursor-not-allowed text-white font-semibold text-sm rounded-lg transition-colors flex items-center justify-center gap-2"
          >
            {uploading ? (
              <>
                <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Processing…
              </>
            ) : 'Submit for Validation'}
          </button>
        </>
      ) : (
        /* Result card */
        <div className="space-y-4">
          <div className="bg-green-900/20 border border-green-800/40 rounded-xl p-4 space-y-3">
            <div className="flex items-center gap-2">
              <span className="text-green-400 text-lg">✓</span>
              <span className="text-sm font-semibold text-green-300">Case Created Successfully</span>
            </div>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="text-gray-500">Case #</div>
              <div className="text-gray-900 font-mono">{result.case_number}</div>
              <div className="text-gray-500">Status</div>
              <div><Badge value={result.status} /></div>
              <div className="text-gray-500">Input Type</div>
              <div className="text-gray-700">{result.input_type}</div>
              <div className="text-gray-500">Country</div>
              <div className="text-gray-700">{result.country_code ?? '—'}</div>
            </div>
            <p className="text-xs text-gray-500">
              The file is being processed in the background. Check the cases table for results — it may take a few seconds.
            </p>
          </div>
          <div className="flex gap-2">
            <button onClick={reset}
              className="flex-1 py-2 bg-gray-100 hover:bg-gray-200 text-gray-900 text-sm font-medium rounded-lg transition-colors">
              Upload Another
            </button>
            <button onClick={onClose}
              className="flex-1 py-2 bg-brand-600 hover:bg-brand-700 text-white text-sm font-medium rounded-lg transition-colors">
              Done
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
