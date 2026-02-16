import React, { useState } from 'react';
import axios from 'axios';

const UploadPage = () => {
  const [url, setUrl] = useState('');
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const handleUrlSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await axios.post('/api/v1/ingest/url', { url });
      setResult({
        type: 'url',
        data: {
          source_id: response.data.source_id,
          source_type: response.data.source_type,
          status: response.data.status,
          message: response.data.message
        }
      });
      setUrl('');
    } catch (err) {
      setError(err.response?.data?.detail || 'Error ingesting URL');
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e) => {
    e.preventDefault();
    if (!file) return;

    setLoading(true);
    setError(null);
    setResult(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post('/api/v1/ingest/file', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      });
      setResult({
        type: 'file',
        data: response.data
      });
      setFile(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Error uploading file');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-3xl font-bold text-gray-900 mb-8">
        Add Knowledge Sources
      </h1>

      {/* URL Ingestion */}
      <div className="bg-white shadow rounded-lg p-6 mb-6">
        <h2 className="text-xl font-semibold mb-4">Ingest from URL</h2>
        <p className="text-gray-600 mb-4">
          Add content from GitHub repositories or websites
        </p>
        <form onSubmit={handleUrlSubmit} className="space-y-4">
          <div>
            <input
              type="text"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://github.com/user/repo or https://example.com"
              className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              disabled={loading}
            />
          </div>
          <button
            type="submit"
            disabled={loading || !url}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? 'Processing...' : 'Ingest URL'}
          </button>
        </form>

        <div className="mt-4 space-y-2 text-sm text-gray-600">
          <p><strong>Examples:</strong></p>
          <ul className="list-disc list-inside space-y-1">
            <li>GitHub: https://github.com/anthropics/anthropic-sdk-python</li>
            <li>Website: https://docs.anthropic.com</li>
          </ul>
        </div>
      </div>

      {/* File Upload */}
      <div className="bg-white shadow rounded-lg p-6">
        <h2 className="text-xl font-semibold mb-4">Upload File</h2>
        <p className="text-gray-600 mb-4">
          Upload documents, code files, or other text-based files
        </p>
        <form onSubmit={handleFileUpload} className="space-y-4">
          <div>
            <input
              type="file"
              onChange={(e) => setFile(e.target.files[0])}
              accept=".txt,.md,.pdf,.docx,.py,.js,.ts,.java,.cpp,.json,.yaml,.yml"
              className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              disabled={loading}
            />
          </div>
          <button
            type="submit"
            disabled={loading || !file}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
          >
            {loading ? 'Uploading...' : 'Upload File'}
          </button>
        </form>

        <div className="mt-4 text-sm text-gray-600">
          <p><strong>Supported formats:</strong></p>
          <p>Code: .py, .js, .ts, .java, .cpp</p>
          <p>Documents: .txt, .md, .pdf, .docx</p>
          <p>Config: .json, .yaml, .yml</p>
        </div>
      </div>

      {/* Result Display */}
      {result && (
        <div className="mt-6 bg-green-50 border border-green-200 rounded-lg p-4">
          <h3 className="text-lg font-semibold text-green-900 mb-2">
            Success!
          </h3>
          {result.type === 'url' && (
            <div className="text-sm text-green-800">
              <p><strong>Source ID:</strong> {result.data.source_id}</p>
              <p><strong>Type:</strong> {result.data.source_type}</p>
              <p><strong>Status:</strong> {result.data.status}</p>
              <p className="mt-2">{result.data.message}</p>
            </div>
          )}
          {result.type === 'file' && (
            <div className="text-sm text-green-800">
              <p><strong>Filename:</strong> {result.data.filename}</p>
              <p><strong>Status:</strong> {result.data.status}</p>
              <p><strong>Chunks created:</strong> {result.data.chunks}</p>
            </div>
          )}
        </div>
      )}

      {/* Error Display */}
      {error && (
        <div className="mt-6 bg-red-50 border border-red-200 rounded-lg p-4">
          <h3 className="text-lg font-semibold text-red-900 mb-2">
            Error
          </h3>
          <p className="text-sm text-red-800">{error}</p>
        </div>
      )}
    </div>
  );
};

export default UploadPage;
