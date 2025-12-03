from django.db import models

# Create your models here.

class Personaje(models.Model):
    nombre = models.CharField(max_length=50)
    imagen = models.ImageField(upload_to="statics")
    
    def __str__(self):
        return self.nombre
    
class Muro(models.Model):
    x = models.IntegerField()
    y = models.IntegerField()
    x1 = models.IntegerField()
    y1 = models.IntegerField()
    grosor = models.IntegerField(default=5)
    nivel = models.IntegerField(default=1) 

    def __str__(self):
        return f"Muro ({self.x}, {self.y}) a ({self.x1}, {self.y1})"
    