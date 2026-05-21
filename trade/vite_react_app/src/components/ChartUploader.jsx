import { useRef, useState } from 'react';
import { UploadCloud, Image as ImageIcon, AlertCircle, CheckCircle, Loader2 } from 'lucide-react';
import { isValidImageType, getBackendUrl } from '../utils/helpers';

export default function ChartUploader({ onUpload }) {
  const fileInputRef = useRef(null);
  
  // Store image and preview in local state
  const [imageFile, setImageFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [error, setError] = useState('');
  const [isValidating, setIsValidating] = useState(false);
  const [validationResult, setValidationResult] = useState(null);

  const validateChartImage = async (file) => {
    setIsValidating(true);
    setError('');
    setValidationResult(null);

    try {
      const formData = new FormData();
      formData.append('image', file);

      const backendUrl = getBackendUrl();
      const response = await fetch(backendUrl + '/api/validate-chart', {
        method: 'POST',
        body: formData
      });

      const result = await response.json();
      
      setValidationResult(result);
      
      if (!result.valid) {
        setError(result.message || 'This is not a trading chart. Please upload a valid chart image.');
        setImageFile(null);
        setPreview(null);
        return false;
      }
      
      return true;
      
    } catch (err) {
      console.error('Validation error:', err);
      setError('Failed to validate image. Please try again.');
      return false;
    } finally {
      setIsValidating(false);
    }
  };

  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    setError('');
    setValidationResult(null);
    
    if (file) {
      // 1. Accept JPG/PNG validation
      if (!isValidImageType(file)) {
        setError('Please upload a valid JPG or PNG image.');
        return;
      }
      
      // 2. Validate file size (<5MB)
      const maxSizeInBytes = 5 * 1024 * 1024; // 5MB
      if (file.size > maxSizeInBytes) {
        setError('File size must be less than 5MB.');
        return;
      }

      // 3. Show preview immediately
      setPreview(URL.createObjectURL(file));
      
      // 4. Validate if it's a chart
      const isValid = await validateChartImage(file);
      
      if (isValid) {
        // 5. Store image in state
        setImageFile(file);
        
        // Pass file up to parent if needed
        if (onUpload) {
          onUpload(file);
        }
      }
    }
  };

  return (
    <div className="flex flex-col gap-4">
      {/* Validation Status */}
      {isValidating && (
        <div className="bg-blue-500/10 border border-blue-500/50 text-blue-400 p-3 rounded-lg flex items-center gap-2 text-sm">
          <Loader2 size={16} className="animate-spin" />
          Validating image...
        </div>
      )}
      
      {/* Success Message */}
      {validationResult?.valid && !isValidating && (
        <div className="bg-green-500/10 border border-green-500/50 text-green-400 p-3 rounded-lg flex items-center gap-2 text-sm">
          <CheckCircle size={16} />
          <div className="flex-1">
            <div className="font-medium">Valid trading chart detected!</div>
            {validationResult.confidence && (
              <div className="text-xs opacity-75 mt-1">
                Confidence: {validationResult.confidence}%
                {validationResult.detected_features?.length > 0 && (
                  <span> • Features: {validationResult.detected_features.join(', ')}</span>
                )}
              </div>
            )}
          </div>
        </div>
      )}
      
      {/* Error Message Display */}
      {error && (
        <div className="bg-red-500/10 border border-red-500/50 text-red-500 p-3 rounded-lg flex items-start gap-2 text-sm">
          <AlertCircle size={16} className="mt-0.5 flex-shrink-0" />
          <div>
            <div className="font-medium">❌ Invalid Image</div>
            <div className="mt-1">{error}</div>
            {validationResult?.reason && (
              <div className="mt-2 text-xs opacity-75">
                Reason: {validationResult.reason}
              </div>
            )}
          </div>
        </div>
      )}
      
      {/* Upload Area */}
      <div 
        className={`bg-slate-950 border-2 border-dashed rounded-2xl h-[300px] flex flex-col items-center justify-center text-center relative overflow-hidden transition-all cursor-pointer group ${
          isValidating 
            ? 'border-blue-500/50 opacity-75' 
            : validationResult?.valid 
              ? 'border-green-500/50' 
              : error 
                ? 'border-red-500/50' 
                : 'border-slate-700 hover:border-blue-500/50'
        }`}
        onClick={() => !isValidating && fileInputRef.current?.click()}
      >
        {preview ? (
          <>
            <img 
              src={preview} 
              alt="Chart Preview" 
              className={`absolute inset-0 w-full h-full object-cover transition-opacity ${
                isValidating ? 'opacity-50' : 'opacity-90 group-hover:opacity-100'
              }`}
            />
            {isValidating && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/50">
                <div className="flex flex-col items-center gap-3 text-blue-400">
                  <Loader2 size={32} className="animate-spin" />
                  <span className="text-sm font-medium">Validating chart...</span>
                </div>
              </div>
            )}
            {validationResult?.valid && !isValidating && (
              <div className="absolute top-4 right-4 bg-green-500 text-white p-2 rounded-full shadow-lg">
                <CheckCircle size={20} />
              </div>
            )}
          </>
        ) : (
          <div className="flex flex-col items-center gap-4 text-slate-500 group-hover:text-blue-400 transition-colors">
            <UploadCloud size={48} strokeWidth={1.5} />
            <div>
              <p className="font-medium text-slate-300">Click to upload chart</p>
              <p className="text-sm mt-1">PNG, JPG up to 5MB</p>
              <p className="text-xs mt-2 text-slate-600">Chart will be validated automatically</p>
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
        disabled={isValidating}
      />
      
      {preview && !isValidating && (
        <button 
          onClick={() => fileInputRef.current?.click()}
          className="flex items-center justify-center gap-2 py-3 bg-slate-800 hover:bg-slate-700 text-slate-200 rounded-xl transition-colors font-medium border border-slate-700"
        >
          <ImageIcon size={18} />
          Change Image
        </button>
      )}
    </div>
  );
}
