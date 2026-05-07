export const isValidImageType = (file) => {
  const validTypes = ['image/jpeg', 'image/png', 'image/jpg'];
  return validTypes.includes(file.type);
};

export const formatPercentage = (value) => {
  return `${value}%`;
};
