import React, { useState, useEffect, useCallback } from 'react';
import './FileBrowser.css';

const FileBrowser = ({ isOpen, onClose }) => {
  const [files, setFiles] = useState([]);
  const [currentPath, setCurrentPath] = useState('/');
  const [loading, setLoading] = useState(false);
  const [expandedFolders, setExpandedFolders] = useState(new Set());
  const [sandboxAvailable, setSandboxAvailable] = useState(false);
  const [checkingAvailability, setCheckingAvailability] = useState(true);
  const [sandboxStatus, setSandboxStatus] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedFile, setSelectedFile] = useState(null);
  const [filePreview, setFilePreview] = useState(null);
  const [showPreview, setShowPreview] = useState(false);

  const checkSandboxAvailability = async () => {
    try {
      const response = await fetch('/api/sandbox/available');
      const data = await response.json();
      setSandboxStatus(data);
      setSandboxAvailable(data.available);
    } catch (error) {
      console.error('Error checking sandbox availability:', error);
      setSandboxAvailable(false);
      setSandboxStatus({ available: false, error: 'Failed to connect to sandbox service' });
    } finally {
      setCheckingAvailability(false);
    }
  };

  const fetchFiles = useCallback(async () => {
    if (!sandboxAvailable) return;
    
    setLoading(true);
    try {
      const response = await fetch(`/api/files/list?path=${encodeURIComponent(currentPath)}`);
      if (response.ok) {
        const data = await response.json();
        setFiles(data.files || []);
      } else {
        console.error('Failed to fetch files');
        setFiles([]);
      }
    } catch (error) {
      console.error('Error fetching files:', error);
      setFiles([]);
    } finally {
      setLoading(false);
    }
  }, [sandboxAvailable, currentPath]);

  useEffect(() => {
    if (isOpen) {
      checkSandboxAvailability();
    }
  }, [isOpen]);

  useEffect(() => {
    if (isOpen && sandboxAvailable) {
      fetchFiles();
    }
  }, [isOpen, sandboxAvailable, fetchFiles]);

  // Listen for file operation notifications
  useEffect(() => {
    const handleFileOperation = (event) => {
      if (isOpen) {
        // Refresh files when a file operation occurs
        fetchFiles();
      }
    };

    window.addEventListener('fileOperationNotification', handleFileOperation);
    
    return () => {
      window.removeEventListener('fileOperationNotification', handleFileOperation);
    };
  }, [isOpen, fetchFiles]);

  const refreshFiles = () => {
    fetchFiles();
  };

  const previewFile = async (filePath, fileName) => {
    try {
      const response = await fetch(`/api/files/content?path=${encodeURIComponent(filePath)}`);
      if (response.ok) {
        const data = await response.json();
        setFilePreview({
          name: fileName,
          content: data.content,
          size: data.size || 'Unknown size'
        });
        setShowPreview(true);
      } else {
        console.error('Failed to preview file');
      }
    } catch (error) {
      console.error('Error previewing file:', error);
    }
  };

  const toggleFolder = (folderPath) => {
    const newExpanded = new Set(expandedFolders);
    if (newExpanded.has(folderPath)) {
      newExpanded.delete(folderPath);
    } else {
      newExpanded.add(folderPath);
    }
    setExpandedFolders(newExpanded);
  };

  const goBack = () => {
    // Ensure we use forward slashes and handle path correctly
    const normalizedPath = currentPath.replace(/\\/g, '/');
    const parentPath = normalizedPath.split('/').slice(0, -1).join('/') || '/';
    setCurrentPath(parentPath);
  };

  const formatFileSize = (size) => {
    if (!size || size === 'Unknown size') return '';
    const bytes = parseInt(size);
    if (isNaN(bytes)) return size;
    
    const units = ['B', 'KB', 'MB', 'GB'];
    let unitIndex = 0;
    let fileSize = bytes;
    
    while (fileSize >= 1024 && unitIndex < units.length - 1) {
      fileSize /= 1024;
      unitIndex++;
    }
    
    return `${fileSize.toFixed(unitIndex > 0 ? 1 : 0)} ${units[unitIndex]}`;
  };

  const formatFileDate = (timestamp) => {
    if (!timestamp) return '';
    const date = new Date(timestamp);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const getFileIcon = (fileName, isDirectory, fileType, permissions) => {
    if (isDirectory) {
      return {
        icon: '▦',
        color: '#4a90e2',
        bgColor: 'transparent',
        isFolder: true
      };
    }
    
    const ext = fileName.split('.').pop()?.toLowerCase();
    const fullName = fileName.toLowerCase();
    const isHidden = fileName.startsWith('.');
    const isExecutable = permissions && permissions.includes('x');
    
    // Shell scripts and executables
    if (ext === 'sh' || ext === 'bash' || ext === 'zsh' || fullName === 'bashrc' || fullName === 'zshrc' || fullName.startsWith('.bash') || fullName.startsWith('.zsh') || isExecutable) {
      return { icon: '*', color: isHidden ? '#6b7280' : '#10b981', bgColor: 'transparent' };
    }
    
    // Config files
    if (ext === 'conf' || ext === 'config' || ext === 'cfg' || (fullName.startsWith('.') && !fullName.includes('.log'))) {
      return { icon: '•', color: isHidden ? '#6b7280' : '#f59e0b', bgColor: 'transparent' };
    }
    
    // Programming files
    switch (ext) {
      case 'js':
      case 'jsx':
        return { icon: 'J', color: isHidden ? '#6b7280' : '#eab308', bgColor: 'transparent' };
      case 'ts':
      case 'tsx':
        return { icon: 'T', color: isHidden ? '#6b7280' : '#3b82f6', bgColor: 'transparent' };
      case 'py':
        return { icon: 'P', color: isHidden ? '#6b7280' : '#0ea5e9', bgColor: 'transparent' };
      case 'css':
      case 'scss':
      case 'sass':
        return { icon: 'S', color: isHidden ? '#6b7280' : '#06b6d4', bgColor: 'transparent' };
      case 'html':
      case 'htm':
        return { icon: 'H', color: isHidden ? '#6b7280' : '#ef4444', bgColor: 'transparent' };
      case 'json':
        return { icon: '{', color: isHidden ? '#6b7280' : '#64748b', bgColor: 'transparent' };
      case 'md':
      case 'markdown':
        return { icon: 'M', color: isHidden ? '#6b7280' : '#64748b', bgColor: 'transparent' };
      case 'txt':
      case 'log':
        return { icon: '≡', color: isHidden ? '#6b7280' : '#9ca3af', bgColor: 'transparent' };
      case 'xml':
        return { icon: '<', color: isHidden ? '#6b7280' : '#f97316', bgColor: 'transparent' };
      case 'yml':
      case 'yaml':
        return { icon: '∞', color: isHidden ? '#6b7280' : '#dc2626', bgColor: 'transparent' };
      case 'dockerfile':
        return { icon: 'D', color: isHidden ? '#6b7280' : '#2563eb', bgColor: 'transparent' };
      case 'gitignore':
      case 'gitattributes':
        return { icon: 'G', color: isHidden ? '#6b7280' : '#f97316', bgColor: 'transparent' };
      case 'pkg':
      case 'deb':
      case 'rpm':
      case 'tar':
      case 'gz':
      case 'zip':
        return { icon: '▢', color: isHidden ? '#6b7280' : '#78716c', bgColor: 'transparent' };
      case 'img':
      case 'png':
      case 'jpg':
      case 'jpeg':
      case 'gif':
      case 'svg':
      case 'webp':
        return { icon: '▦', color: isHidden ? '#6b7280' : '#ec4899', bgColor: 'transparent' };
      case 'pdf':
        return { icon: '■', color: isHidden ? '#6b7280' : '#dc2626', bgColor: 'transparent' };
      default:
        // Check if it's likely an executable
        if (!ext && fileType !== 'directory' && isExecutable) {
          return { icon: '*', color: isHidden ? '#6b7280' : '#10b981', bgColor: 'transparent' };
        }
        return { icon: '□', color: isHidden ? '#6b7280' : '#9ca3af', bgColor: 'transparent' };
    }
  };

  const filteredFiles = files.filter(file => 
    file.name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const renderFileTree = (fileList, depth = 0, isLast = false, parentIsLast = []) => {
    return fileList.map((file, index) => {
      const isLastItem = index === fileList.length - 1;
      const isDirectory = file.type === 'directory';
      const fileName = file.name;
      const filePath = file.path;
      const isHidden = fileName.startsWith('.');
      
      const getFileType = (fileName, isDirectory) => {
        if (isDirectory) return 'directory';
        
        const ext = fileName.split('.').pop()?.toLowerCase();
        const fullName = fileName.toLowerCase();
        
        if (ext === 'sh' || ext === 'bash' || ext === 'zsh' || fullName.includes('bash') || fullName.includes('zsh')) {
          return 'shell';
        }
        if (ext === 'conf' || ext === 'config' || ext === 'cfg' || fullName.startsWith('.')) {
          return 'config';
        }
        if (['js', 'jsx', 'ts', 'tsx', 'py'].includes(ext)) {
          return 'script';
        }
        if (['png', 'jpg', 'jpeg', 'gif', 'svg', 'webp'].includes(ext)) {
          return 'image';
        }
        return 'text';
      };
      
      // Generate tree structure indicators
      const generateTreePrefix = () => {
        let prefix = '';
        
        // Add parent tree lines
        for (let i = 0; i < depth; i++) {
          if (i < parentIsLast.length && !parentIsLast[i]) {
            prefix += '│   ';
          } else {
            prefix += '    ';
          }
        }
        
        // Add current level connector
        if (depth > 0) {
          prefix += isLastItem ? '└── ' : '├── ';
        }
        
        return prefix;
      };
      
      const fileIconData = getFileIcon(fileName, isDirectory, file.type, file.permissions);

      return (
        <div key={index} className="file-item">
          <div 
            className={`file-row ${isDirectory ? 'directory' : 'file'} ${selectedFile === filePath ? 'selected' : ''} ${isHidden ? 'hidden-file' : ''} ${index % 2 === 0 ? 'even-row' : 'odd-row'}`}
            data-file-type={getFileType(fileName, isDirectory)}
            data-expanded={isDirectory ? expandedFolders.has(filePath) : undefined}
            data-depth={depth}
            onClick={() => {
              if (isDirectory) {
                toggleFolder(filePath);
              } else {
                setSelectedFile(filePath);
              }
            }}
            onDoubleClick={() => {
              if (!isDirectory) {
                previewFile(filePath, fileName);
              }
            }}
          >
            <span className="tree-prefix">{generateTreePrefix()}</span>
            <span 
              className={`file-icon ${isDirectory ? 'folder-icon' : 'file-icon-type'}`}
              style={{
                color: isDirectory 
                  ? (expandedFolders.has(filePath) ? '#4a90e2' : '#6b7280')
                  : fileIconData.color
              }}
            >
              {isDirectory 
                ? (expandedFolders.has(filePath) ? '▽' : '▷') 
                : fileIconData.icon}
            </span>
            <span className={`file-name ${isHidden ? 'hidden-file-name' : ''}`}>{fileName}</span>
            <div className="file-metadata">
              {file.size && (
                <span className="file-size">{formatFileSize(file.size)}</span>
              )}
              {file.modified && (
                <span className="file-date">{formatFileDate(file.modified)}</span>
              )}
              {file.permissions && (
                <span className="file-permissions">{file.permissions}</span>
              )}
            </div>
            {!isDirectory && (
              <button 
                className="preview-btn"
                onClick={(e) => {
                  e.stopPropagation();
                  previewFile(filePath, fileName);
                }}
                title="Preview file"
              >
                ◉
              </button>
            )}
          </div>
          {isDirectory && expandedFolders.has(filePath) && file.children && (
            <div className="file-children">
              {renderFileTree(file.children, depth + 1, isLastItem, [...parentIsLast, isLastItem])}
            </div>
          )}
        </div>
      );
    });
  };

  if (!isOpen) return null;

  return (
    <div className="file-browser-overlay">
      <div className="file-browser">
        <div className="file-browser-header">
          <h3>Workspace Files</h3>
          <div className="file-browser-controls">
            {currentPath !== '/' && (
              <button onClick={goBack} className="back-button">
                ← Back
              </button>
            )}
            <button onClick={refreshFiles} className="refresh-button" title="Refresh files">
              ⟲
            </button>
            <button onClick={onClose} className="close-button">
              ×
            </button>
          </div>
        </div>
        
        <div className="file-search">
          <input
            type="text"
            placeholder="Search files..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="search-input"
          />
        </div>
        
        <div className="current-path">
          <span className="path-icon">▦</span>
          <span className="path-text">{currentPath.replace(/\\/g, '/')}</span>
        </div>
        
        <div className="file-browser-content">
          {checkingAvailability ? (
            <div className="loading">Checking sandbox availability...</div>
          ) : !sandboxAvailable ? (
            <div className="sandbox-unavailable">
              <span>⚠️</span>
              <h4>Daytona Sandbox Not Available</h4>
              <p>
                {sandboxStatus?.error || 'No active Daytona sandbox found.'}
              </p>
              <p className="sandbox-help">
                The file browser requires an active Daytona sandbox to function. 
                Please ensure your Daytona sandbox is running and try again.
              </p>
              <button 
                onClick={checkSandboxAvailability} 
                className="retry-button"
              >
                🔄 Check Again
              </button>
            </div>
          ) : loading ? (
            <div className="loading">Loading files...</div>
          ) : (
            <div className="file-list">
              {filteredFiles.length === 0 ? (
                <div className="empty-directory">
                  <span>▦</span>
                  <p>{searchTerm ? 'No files match your search' : 'Directory is empty'}</p>
                </div>
              ) : (
                renderFileTree(filteredFiles, 0, false, [])
              )}
            </div>
          )}
        </div>
        
        <div className="file-browser-footer">
          <span className="file-count">
            {searchTerm ? `${filteredFiles.length} of ${files.length} items` : `${files.length} items`}
          </span>
          {selectedFile && (
            <span className="selected-file">Selected: {selectedFile.split('/').pop()}</span>
          )}
        </div>
      </div>
      
      {showPreview && filePreview && (
        <div className="file-preview-overlay">
          <div className="file-preview-modal">
            <div className="preview-header">
              <h4>{filePreview.name}</h4>
              <div className="preview-controls">
                <span className="file-size">{filePreview.size}</span>
                <button 
                  onClick={() => setShowPreview(false)}
                  className="close-preview"
                >
                  ✕
                </button>
              </div>
            </div>
            <div className="preview-content">
              <pre>{filePreview.content}</pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default FileBrowser;