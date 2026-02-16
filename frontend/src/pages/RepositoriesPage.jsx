import React, { useState, useEffect } from 'react';
import axios from 'axios';

const RepositoriesPage = () => {
  const [repositories, setRepositories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchRepositories();
  }, []);

  const fetchRepositories = async () => {
    try {
      const response = await axios.get('/api/v1/repo/list');
      setRepositories(response.data.sources);
      setLoading(false);
    } catch (err) {
      setError(err.response?.data?.detail || 'Error fetching repositories');
      setLoading(false);
    }
  };

  const handleDelete = async (sourceId) => {
    if (!window.confirm('Are you sure you want to delete this source?')) {
      return;
    }

    try {
      await axios.delete(`/api/v1/repo/${sourceId}`);
      await fetchRepositories();
    } catch (err) {
      alert(err.response?.data?.detail || 'Error deleting repository');
    }
  };

  const getStatusBadge = (status) => {
    const colors = {
      pending: 'bg-yellow-100 text-yellow-800',
      processing: 'bg-blue-100 text-blue-800',
      completed: 'bg-green-100 text-green-800',
      failed: 'bg-red-100 text-red-800'
    };

    return (
      <span className={`px-2 py-1 text-xs font-semibold rounded-full ${colors[status] || 'bg-gray-100 text-gray-800'}`}>
        {status}
      </span>
    );
  };

  const getTypeIcon = (type) => {
    const icons = {
      github: '🐙',
      website: '🌐',
      file: '📄'
    };
    return icons[type] || '📦';
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <p className="text-red-800">{error}</p>
      </div>
    );
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900">
          Knowledge Sources
        </h1>
        <button
          onClick={fetchRepositories}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
        >
          Refresh
        </button>
      </div>

      {repositories.length === 0 ? (
        <div className="bg-white shadow rounded-lg p-8 text-center">
          <p className="text-gray-500 text-lg">
            No knowledge sources yet. Upload some content to get started!
          </p>
        </div>
      ) : (
        <div className="grid gap-4">
          {repositories.map((repo) => (
            <div
              key={repo.id}
              className="bg-white shadow rounded-lg p-6 hover:shadow-lg transition-shadow"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center space-x-3 mb-2">
                    <span className="text-2xl">{getTypeIcon(repo.type)}</span>
                    <h3 className="text-xl font-semibold text-gray-900">
                      {repo.name}
                    </h3>
                    {getStatusBadge(repo.status)}
                  </div>
                  
                  <p className="text-sm text-gray-600 mb-2">
                    <strong>Type:</strong> {repo.type}
                  </p>
                  
                  <p className="text-sm text-gray-600 mb-2 break-all">
                    <strong>URL:</strong> {repo.url}
                  </p>
                  
                  <p className="text-xs text-gray-500">
                    Added: {new Date(repo.created_at).toLocaleString()}
                  </p>
                </div>

                <button
                  onClick={() => handleDelete(repo.id)}
                  className="ml-4 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors"
                >
                  Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="mt-8 bg-blue-50 border border-blue-200 rounded-lg p-4">
        <h3 className="font-semibold text-blue-900 mb-2">📊 Statistics</h3>
        <p className="text-sm text-blue-800">
          Total Sources: {repositories.length}
        </p>
        <p className="text-sm text-blue-800">
          Completed: {repositories.filter(r => r.status === 'completed').length}
        </p>
        <p className="text-sm text-blue-800">
          Processing: {repositories.filter(r => r.status === 'processing').length}
        </p>
      </div>
    </div>
  );
};

export default RepositoriesPage;
