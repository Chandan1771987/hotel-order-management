class Order < ApplicationRecord
  belongs_to :menu_item
  belongs_to :customer_info, foreign_key: :customer_id
  has_one :order_payment_info, dependent: :destroy
  has_one :order_delivery_info, dependent: :destroy

  after_create :create_order_payment_info
  after_create :create_order_delivery_info

  KEYS = [:quantity, :order_placed_type]

  IN_PERSON = 'in_person'
  ONLINE = 'online'
  PLACED_TYPES = [IN_PERSON, ONLINE].freeze

  validates :quantity, numericality: { only_integer: true, greater_than: 0 }
  validates :order_placed_type, inclusion: { in: PLACED_TYPES }, if: :order_placed_type_changed?

  validate :menu_item_is_available, if: :menu_item_id_changed?

  before_validation :set_unit_price, if: :menu_item_id_changed?

  def price
    unit_price * quantity.to_i
  end

  def self.create_order(params: )
    order = new(params.slice(:menu_item_id, *KEYS))
    order.customer_info = CustomerInfo.new(params.slice(*CustomerInfo::KEYS))
    order.save
    order
  end

  def create_order_payment_info
    OrderPaymentInfo.create!(order_id: self.id, payment_type: self.order_placed_type.presence || ONLINE)
  end

  def create_order_delivery_info
    OrderDeliveryInfo.create!(order_id: self.id)
  end

  def payment_info
    @payment_info ||= OrderPaymentInfo.find_by_order_id self.id
  end

  def delivery_info
    @delivery_info ||= OrderDeliveryInfo.find_by_order_id self.id
  end

  private

  def menu_item_is_available
    errors.add(:menu_item, 'is not available') if menu_item && !menu_item.available?
  end

  def set_unit_price
    self.unit_price = menu_item.price if menu_item
  end
end
