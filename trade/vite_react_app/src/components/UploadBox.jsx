import { useRef, useState } from 'react';
import { UploadCloud, Image as ImageIcon, AlertCircle, CheckCircle, Loader2 } from 'lucide-react';
import { isValidImageType, isValidFileSize } from '../utils/analysis';
import { getBackendUrl } from '../utils/helpers';

export default function UploadBox({ onUploadReady, disabled }) {
  const fileInputRef = useRef(null);
  
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState('');
  const [isValidating, setIsValidating] = useState(false);
  const [isValid, setIsValid] = useState(false);

  const validateChartImage = async (file) => {
    setIsValidating(true);
    setError('');
    setIsValid(false);

    try {
      const formData = new FormData();
      formData.append('image', file);

      const backendUrl = getBackendUrl();
      const response = await fetch(backendUrl + '/api/validate-chart', {
        method: 'POST',
        body: formData
      });

      const result = await response.json();
      
      if (!result.valid) {
        setError(result.message || '❌ Not a trading chart');
        setPreview(null);
        onUploadReady(null);
        return false;
      }
      
      setIsValid(true);
      return true;
      
    } catch (err) {
      console.error('Validation error:', err);
      setError('Validation failed');
      return false;
    } finally {
      setIsValidating(false);
    }
  };

  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    setError('');
    setIsValid(false);
    
    if (!file) return;

    if (!isValidImageType(file)) {
      setError('Please upload a valid JPG or PNG image.');
      onUploadReady(null);
      return;
    }
    
    if (!isValidFileSize(file, 5)) {
      setError('File size must be less than 5MB.');
      onUploadReady(null);
      return;
    }

    setPreview(URL.createObjectURL(file));
    
    // Validate chart
    const valid = await validateChartImage(file);
    
    if (valid) {
      onUploadReady(file);
    }
  };

  return (
    <div className="flex flex-col gap-3">
      {isValidating && (
        <div className="bg-blue-950/30 text-blue-400 p-2 rounded-lg flex items-center gap-2 text-xs font-mono border border-blue-900/50">
          <Loader2 size={12} className="animate-spin" />
          Validating...
        </div>
      )}
      
      {isValid && !isValidating && (
        <div className="bg-green-950/30 text-green-400 p-2 rounded-lg flex items-center gap-2 text-xs font-mono border border-green-900/50">
          <CheckCircle size={12} />
          Valid chart ✓
        </div>
      )}
      
      {error && (
        <div className="bg-red-950/30 text-red-400 p-2 rounded-lg flex items-center gap-2 text-xs font-mono border border-red-900/50">
          <AlertCircle size={12} />
          {error}
        </div>
      )}
      
      <div 
        className={`bg-purple-50/50 border border-dashed rounded-xl h-48 flex flex-col items-center justify-center text-center relative overflow-hidden transition-colors ${
          disabled || isValidating
            ? 'opacity-50 cursor-not-allowed border-purple-200' 
            : isValid 
              ? 'border-green-500 cursor-pointer group'
              : error
                ? 'border-red-500 cursor-pointer group'
                : 'border-purple-300 hover:border-purple-500 cursor-pointer group'
        }`}
        onClick={() => !disabled && !isValidating && fileInputRef.current?.click()}
      >
        {preview ? (
          <>
            <img 
              src={preview} 
              alt="Chart Preview" 
              className={`absolute inset-0 w-full h-full object-cover transition-opacity filter ${
                isValidating 
                  ? 'opacity-30 grayscale' 
                  : 'opacity-60 group-hover:opacity-100 grayscale group-hover:grayscale-0'
              }`}
            />
            {isValidating && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/30">
                <Loader2 size={24} className="animate-spin text-blue-400" />
              </div>
            )}
            {isValid && !isValidating && (
              <div className="absolute top-2 right-2 bg-green-500 text-white p-1 rounded-full">
                <CheckCircle size={14} />
              </div>
            )}
          </>
        ) : (
          <div className="flex flex-col items-center gap-3 text-zinc-600 group-hover:text-zinc-300 transition-colors">
            <UploadCloud size={28} strokeWidth={1.5} />
            <div>
              <p className="font-mono text-xs tracking-wider uppercase">Upload Vector</p>
              <p className="font-mono text-[9px] text-zinc-500 mt-1">Auto-validated</p>
            </div>
          </div>
        )}
      </div>

      <input 
        type="file" 
        ref={fileInputRef} 
        onChange={handleFileChange} 
        accept="image/png, image/jpeg" 
        className="hidden" 
        disabled={disabled || isValidating}
      />
      
      {preview && !disabled && !isValidating && (
        <button 
          onClick={() => fileInputRef.current?.click()}
          className="flex items-center justify-center gap-2 py-2 bg-purple-100 hover:bg-purple-200 text-purple-600 hover:text-purple-800 border border-purple-300 rounded-lg transition-colors font-mono text-xs uppercase tracking-widest"
        >
          <ImageIcon size={14} />
          Replace
        </button>
      )}
    </div>
  );
}
