import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [quote, setQuote] = useState('');
  const [extractedText, setExtractedText] = useState('');
  const [selectedStyle, setSelectedStyle] = useState('based on sentiment');
  const [wallpapers, setWallpapers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [sentiment, setSentiment] = useState('');
  const [sessionId] = useState(() => `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`);
  
  const styleOptions = [
    'based on sentiment',
    'minimalist', 
    'artistic',
    'nature',
    'abstract',
    'vintage'
  ];

  const handleImageUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append('file', file);

    try {
      setLoading(true);
      const response = await axios.post(`${API}/extract-text`, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      
      setExtractedText(response.data.extracted_text);
      if (response.data.extracted_text && !quote) {
        setQuote(response.data.extracted_text);
      }
    } catch (error) {
      console.error('Error extracting text:', error);
      alert('Failed to extract text from image. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const generateWallpapers = async () => {
    if (!quote.trim()) {
      alert('Please enter a quote or upload an image with text.');
      return;
    }

    try {
      setLoading(true);
      setSentiment('');
      setWallpapers([]);
      
      const response = await axios.post(`${API}/generate-wallpaper`, {
        quote_text: quote.trim(),
        style_preference: selectedStyle,
        session_id: sessionId
      });

      setSentiment(response.data.sentiment);
      setWallpapers(response.data.wallpaper_images);
    } catch (error) {
      console.error('Error generating wallpapers:', error);
      alert('Failed to generate wallpapers. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const downloadImage = (base64Image, index) => {
    const link = document.createElement('a');
    link.href = `data:image/png;base64,${base64Image}`;
    link.download = `wallpaper_${Date.now()}_${index + 1}.png`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900">
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-6xl font-bold text-white mb-4 bg-gradient-to-r from-pink-400 to-purple-300 bg-clip-text text-transparent">
            SentiWalls
          </h1>
          <p className="text-xl text-gray-300 max-w-2xl mx-auto">
            Transform your favorite quotes into beautiful wallpapers with AI-powered sentiment analysis
          </p>
        </div>

        {/* Main Content */}
        <div className="max-w-4xl mx-auto">
          {/* Input Section */}
          <div className="bg-white/10 backdrop-blur-lg rounded-3xl p-8 mb-8 border border-white/20">
            <h2 className="text-2xl font-semibold text-white mb-6">Create Your Wallpaper</h2>
            
            {/* Quote Input */}
            <div className="mb-6">
              <label className="block text-white text-sm font-medium mb-2">
                Enter Your Quote
              </label>
              <textarea
                value={quote}
                onChange={(e) => setQuote(e.target.value)}
                placeholder="Enter your favorite quote here..."
                className="w-full h-32 px-4 py-3 bg-white/20 border border-white/30 rounded-xl text-white placeholder-gray-300 focus:outline-none focus:ring-2 focus:ring-purple-400 focus:border-transparent resize-none"
              />
            </div>

            {/* Image Upload */}
            <div className="mb-6">
              <label className="block text-white text-sm font-medium mb-2">
                Or Upload Image with Quote (OCR)
              </label>
              <div className="relative">
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleImageUpload}
                  className="w-full px-4 py-3 bg-white/20 border border-white/30 rounded-xl text-white file:mr-4 file:py-2 file:px-4 file:rounded-lg file:border-0 file:text-sm file:font-medium file:bg-purple-500 file:text-white hover:file:bg-purple-600 focus:outline-none focus:ring-2 focus:ring-purple-400"
                />
              </div>
              {extractedText && (
                <div className="mt-3 p-3 bg-green-500/20 border border-green-400/30 rounded-lg">
                  <p className="text-green-300 text-sm font-medium mb-1">Extracted Text:</p>
                  <p className="text-white text-sm">{extractedText}</p>
                </div>
              )}
            </div>

            {/* Style Selection */}
            <div className="mb-6">
              <label className="block text-white text-sm font-medium mb-2">
                Style Preference
              </label>
              <select
                value={selectedStyle}
                onChange={(e) => setSelectedStyle(e.target.value)}
                className="w-full px-4 py-3 bg-white/20 border border-white/30 rounded-xl text-white focus:outline-none focus:ring-2 focus:ring-purple-400 focus:border-transparent"
              >
                {styleOptions.map((style) => (
                  <option key={style} value={style} className="bg-gray-800">
                    {style.charAt(0).toUpperCase() + style.slice(1)}
                  </option>
                ))}
              </select>
            </div>

            {/* Generate Button */}
            <button
              onClick={generateWallpapers}
              disabled={loading || !quote.trim()}
              className="w-full bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600 disabled:from-gray-400 disabled:to-gray-500 text-white font-semibold py-4 px-8 rounded-xl transition-all duration-300 transform hover:scale-[1.02] disabled:scale-100 disabled:cursor-not-allowed shadow-lg"
            >
              {loading ? (
                <div className="flex items-center justify-center">
                  <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-white mr-3"></div>
                  Generating Wallpapers...
                </div>
              ) : (
                'Generate Wallpapers'
              )}
            </button>

            {/* Sentiment Display */}
            {sentiment && (
              <div className="mt-4 p-3 bg-blue-500/20 border border-blue-400/30 rounded-lg">
                <p className="text-blue-300 text-sm font-medium">
                  Detected Sentiment: <span className="text-white capitalize">{sentiment}</span>
                </p>
              </div>
            )}
          </div>

          {/* Wallpaper Gallery */}
          {wallpapers.length > 0 && (
            <div className="bg-white/10 backdrop-blur-lg rounded-3xl p-8 border border-white/20">
              <h2 className="text-2xl font-semibold text-white mb-6">Your Generated Wallpapers</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {wallpapers.map((wallpaper, index) => (
                  <div key={index} className="group relative">
                    <div className="aspect-[9/16] bg-white/5 rounded-2xl overflow-hidden border border-white/20 hover:border-white/40 transition-all duration-300">
                      <img
                        src={`data:image/png;base64,${wallpaper}`}
                        alt={`Generated wallpaper ${index + 1}`}
                        className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
                      />
                      <div className="absolute inset-0 bg-black/0 group-hover:bg-black/20 transition-all duration-300 flex items-center justify-center">
                        <button
                          onClick={() => downloadImage(wallpaper, index)}
                          className="opacity-0 group-hover:opacity-100 bg-white/90 hover:bg-white text-gray-800 font-semibold py-2 px-4 rounded-lg transition-all duration-300 transform translate-y-2 group-hover:translate-y-0"
                        >
                          Download
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="text-center mt-12 text-gray-400">
          <p>Create beautiful wallpapers from your favorite quotes with AI</p>
        </div>
      </div>
    </div>
  );
}

export default App;
