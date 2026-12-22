require 'test_helper'

class OrdersControllerTest < ActionDispatch::IntegrationTest
  setup { sign_in create_user }

  test 'creates an order with its customer, payment and delivery records' do
    item = create_menu_item
    post orders_path, params: { menu_item_id: item.id, order: { quantity: 2, order_placed_type: 'online', name: 'Asha' } }
    order = Order.last
    assert_redirected_to order_path(order)
    assert_equal 'Asha', order.customer_info.name
    assert_equal OrderPaymentInfo::PENDING, order.payment_info.status
    assert_equal OrderDeliveryInfo::PENDING, order.delivery_info.status
  end

  test 'destroying an order removes its payment and delivery records' do
    order = create_order
    assert_difference ['OrderPaymentInfo.count', 'OrderDeliveryInfo.count'], -1 do
      delete order_path(order)
    end
  end

  test 'shows errors for an invalid order' do
    assert_no_difference 'Order.count' do
      post orders_path, params: { menu_item_id: '', order: { quantity: 1, order_placed_type: 'online', name: 'Asha' } }
    end
    assert_select '.negative.message', /Menu item must exist/
  end
end
