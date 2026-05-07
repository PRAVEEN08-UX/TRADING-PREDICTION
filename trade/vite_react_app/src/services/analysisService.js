export const analyzeImageMock = async (imageFile) => {
  // Simulate network request delay (e.g., calling OpenAI Vision API)
  return new Promise((resolve) => {
    setTimeout(() => {
      // Generate randomized but valid AI scores
      const bullish = Math.floor(Math.random() * 100);
      const bearish = 100 - bullish;
      
      resolve({
        bullish,
        bearish,
        fileName: imageFile.name,
      });
    }, 2000);
  });
};
