// src/components/DirectoryListing.jsx
import React from 'react';
import './DirectoryListing.css';

// Simple SVG icons for files and directories
const DirectoryIcon = () => (
  <svg width="1em" height="1em" viewBox="0 0 24 24" fill="currentColor">
    <path d="M10 4H4c-1.11 0-2 .89-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V8c0-1.11-.9-2-2-2h-8l-2-2z"></path>
  </svg>
);

const FileIcon = () => (
  <svg width="1em" height="1em" viewBox="0 0 24 24" fill="currentColor">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6zM6 20V4h7v5h5v11H6z"></path>
  </svg>
);

const DirectoryListing = ({ textContent }) => {
  const parsedItems = React.useMemo(() => {
    if (!textContent) return [];

    // Extract the directory listing content, handling tool result wrappers and nested JSON
    let directoryContent = textContent;
    
    // Handle multiple layers of nested JSON structure
    try {
      if (typeof textContent === 'string' && textContent.includes('content') && textContent.includes('text')) {
        let extracted = textContent;
        let maxIterations = 5; // Prevent infinite loops
        
        // Keep extracting until we find the actual content or hit max iterations
        while (maxIterations > 0 && (extracted.includes('"content"') || extracted.includes("'content'"))) {
          let newExtracted = null;
          
          // Pattern 1: Find the deepest "text": "content" (handles escaped JSON)
          const deepTextMatch = extracted.match(/"text":\s*"([^"]+(?:\\.[^"]*)*)"/g);
          if (deepTextMatch && deepTextMatch.length > 0) {
            // Take the last (deepest) match
            const lastMatch = deepTextMatch[deepTextMatch.length - 1];
            const contentMatch = lastMatch.match(/"text":\s*"([^"]+(?:\\.[^"]*)*)"/);
            if (contentMatch) {
              newExtracted = contentMatch[1];
            }
          }
          
          // Pattern 2: Python dict style 'text': 'content'
          if (!newExtracted) {
            const pyTextMatch = extracted.match(/'text':\s*'([^']+(?:\\.[^']*)*)'/);
            if (pyTextMatch) {
              newExtracted = pyTextMatch[1];
            }
          }
          
          // Pattern 3: Handle the specific case from your example
          if (!newExtracted && extracted.includes('Directory:')) {
            // Try to extract just the directory content
            const dirMatch = extracted.match(/Directory:[^"'}]+/);
            if (dirMatch) {
              newExtracted = dirMatch[0];
              break; // We found the directory content
            }
          }
          
          if (newExtracted && newExtracted !== extracted) {
            // Unescape the string content
            extracted = newExtracted
              .replace(/\\n/g, '\n')
              .replace(/\\"/g, '"')
              .replace(/\\'/g, "'")
              .replace(/\\\\/g, '\\')
              .replace(/\\t/g, '\t');
            maxIterations--;
          } else {
            break; // No more extraction possible
          }
        }
        
        // If we successfully extracted content, use it
        if (extracted !== textContent) {
          directoryContent = extracted;
        }
      }
    } catch (e) {
      // If parsing fails, continue with original content
      console.log('Failed to parse nested JSON, using original content:', e);
    }
    
    // Extract the directory listing content from any remaining wrappers
    const directoryMatch = directoryContent.match(/Directory:[\s\S]*/);
    if (directoryMatch) {
      directoryContent = directoryMatch[0];
    }

    // Regex to capture file details: [FILE] name (size)
    const fileRegex = /\[FILE\]\s+(.+?)\s+\((.+?)\)/;
    // Regex to capture directory details: [DIR] name
    const dirRegex = /\[DIR\]\s+(.+)/;

    return directoryContent
      .split('\n') // Split the string into individual lines
      .map(line => line.trim()) // Trim whitespace from each line
      .filter(line => line.startsWith('[DIR]') || line.startsWith('[FILE]')) // Only keep lines that are files or directories
      .map(line => {
        const fileMatch = line.match(fileRegex);
        if (fileMatch) {
          return { type: 'file', name: fileMatch[1], size: fileMatch[2] };
        }

        const dirMatch = line.match(dirRegex);
        if (dirMatch) {
          return { type: 'dir', name: dirMatch[1], size: null };
        }
        
        return null;
      })
      .filter(Boolean); // Filter out any null results from non-matching lines
  }, [textContent]); // This parsing logic only re-runs when textContent changes

  if (parsedItems.length === 0) {
    // If parsing fails or the content is not a directory list, render the content more cleanly
    let displayText = textContent;
    
    // Try to extract readable content from nested JSON structure
    if (typeof textContent === 'string' && 
        (textContent.includes("'content'") || textContent.includes('"content"')) && 
        (textContent.includes("'type': 'text'") || textContent.includes('"type": "text"'))) {
      try {
        let extracted = null;
        
        // Try the same patterns as above
        const jsonTextMatch = textContent.match(/"text":\s*"([^"]+(?:\\.[^"]*)*)"/);
        if (jsonTextMatch) {
          extracted = jsonTextMatch[1];
        }
        
        if (!extracted) {
          const pyTextMatch = textContent.match(/'text':\s*'([^']+(?:\\.[^']*)*)'/);
          if (pyTextMatch) {
            extracted = pyTextMatch[1];
          }
        }
        
        if (!extracted) {
          const mixedMatch = textContent.match(/text['"]:\s*['"]([^'"]+(?:\\.[^'"]*)*)['"]/) ;
          if (mixedMatch) {
            extracted = mixedMatch[1];
          }
        }
        
        if (extracted) {
          displayText = extracted
            .replace(/\\n/g, '\n')
            .replace(/\\"/g, '"')
            .replace(/\\'/g, "'")
            .replace(/\\\\/g, '\\')
            .replace(/\\t/g, '\t');
        }
      } catch (e) {
        console.log('Failed to clean up nested JSON for display');
      }
    }
    
    return <pre>{displayText}</pre>;
  }

  return (
    <div className="dir-listing-container">
      <div className="dir-listing-header">Directory Contents</div>
      <ul className="dir-listing">
        {parsedItems.map((item, index) => (
          <li key={index} className="dir-item">
            <span className="item-icon">
              {item.type === 'dir' ? <DirectoryIcon /> : <FileIcon />}
            </span>
            <span className="item-name">{item.name}</span>
            {item.size && <span className="item-size">{item.size}</span>}
          </li>
        ))}
      </ul>
    </div>
  );
};

export default DirectoryListing;