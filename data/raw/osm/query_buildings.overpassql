[out:json][timeout:60];
(
  way["building"](around:400,35.222038,33.417558);
  relation["building"](around:400,35.222038,33.417558);
  way["amenity"="university"](around:1500,35.222038,33.417558);
  relation["amenity"="university"](around:1500,35.222038,33.417558);
);
out body geom;
