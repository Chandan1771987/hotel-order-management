from django.urls import path

from . import views


def pages(prefix, name):
    return [
        path(prefix, getattr(views, f'{name}_list'), name=f'{name}_list'),
        path(f'{prefix}/new', getattr(views, f'{name}_new'), name=f'{name}_new'),
        path(f'{prefix}/<int:pk>', getattr(views, f'{name}_detail'), name=f'{name}_detail'),
        path(f'{prefix}/<int:pk>/edit', getattr(views, f'{name}_edit'), name=f'{name}_edit'),
        path(f'{prefix}/<int:pk>/delete', getattr(views, f'{name}_delete'), name=f'{name}_delete'),
    ]


urlpatterns = [
    path('', views.order_list, name='home'),
    *pages('orders', 'order'),
    path('orders/<int:pk>/status', views.order_status, name='order_status'),
    path('media/<path:path>', views.photo, name='photo'),
    path('menu_items.json', views.menu_json, name='menu_json'),
    *pages('menu_items', 'menu'),
    *pages('customer_infos', 'customer'),
    *pages('order_payment_info', 'payment'),
    *pages('order_delivery_info', 'delivery'),
]
