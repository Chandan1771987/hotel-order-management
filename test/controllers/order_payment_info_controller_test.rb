require 'test_helper'

class OrderPaymentInfoControllerTest < ActionDispatch::IntegrationTest
  setup do
    sign_in create_user
    @payment = create_order.payment_info
  end

  test 'updates the payment status and type' do
    patch order_payment_info_path(@payment), params: { order_payment_info: { status: OrderPaymentInfo::PAID, payment_type: 'online' } }
    assert_redirected_to order_payment_info_path(@payment)
    assert_equal [OrderPaymentInfo::PAID, 'online'], [@payment.reload.status, @payment.payment_type]
  end

  test 'orders still list after a payment record is destroyed' do
    delete order_payment_info_path(@payment)
    assert_redirected_to order_payment_info_index_path
    get orders_path
    assert_response :success
  end

  test 'an order cannot have two payment records' do
    assert_no_difference 'OrderPaymentInfo.count' do
      post order_payment_info_index_path, params: { order_payment_info: { order_id: @payment.order_id, status: 'paid' } }
    end
    assert_select '.negative.message', /Order has already been taken/
  end
end
