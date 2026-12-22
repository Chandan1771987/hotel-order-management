ENV['RAILS_ENV'] ||= 'test'
require_relative '../config/environment'
require 'rails/test_help'

class ActiveSupport::TestCase
  def create_user(attributes = {})
    @user_sequence = @user_sequence.to_i + 1
    User.create!({ email: "user#{@user_sequence}@example.com", password: 'example-pass', approved_at: Time.current }.merge(attributes))
  end

  def create_menu_item(attributes = {})
    MenuItem.create!({ name: 'Masala Dosa', price: '60' }.merge(attributes))
  end

  def create_order(attributes = {})
    attributes = attributes.dup
    created_at = attributes.delete(:created_at)
    payment_status = attributes.delete(:payment_status)
    menu_item = attributes.delete(:menu_item) || create_menu_item
    params = { menu_item_id: menu_item.id, quantity: 1, order_placed_type: Order::IN_PERSON, name: 'Asha' }
    order = Order.create_order(params: params.merge(attributes).with_indifferent_access)
    order.update_columns(created_at: created_at) if created_at
    order.payment_info.update!(status: payment_status) if payment_status
    order
  end
end

class ActionDispatch::IntegrationTest
  include Devise::Test::IntegrationHelpers
end
